# A part of Telegram Desktop Accessibility for NVDA
# Copyright (C) 2026 Ken Chang
# This file is covered by the GNU General Public License.
# See the file COPYING.txt for more details.

"""Commands that use the command line interface of Telegram Desktop 7.6 and later.

Telegram's program, started with one of these options, passes it to the Telegram
that is already running and prints the answer. Its answers and errors are JSON
with fixed English words, whatever the display language of Telegram, so nothing
here depends on Telegram's translations.

Telegram lets other programs control it only after the user has allowed that in
two boxes of its own. Their buttons come in a random order, so that no program
can press them. This module only tells the user what to do there. It never
presses anything in those boxes and never repeats a command by itself, as each
refused command opens them again.

NVDA does not load a module with a leading underscore as a global plug-in;
``globalPlugins.telegramDesktop`` loads it and owns the commands.
"""

from __future__ import annotations

import ctypes
import json
import ntpath
import os
import posixpath
import re
import subprocess
import sys
import threading
from collections.abc import Callable, Iterable, Sequence
from typing import Any, NamedTuple, cast

import addonHandler
import config
import core
from logHandler import log
import ui
import wx


if "_" not in globals():
	_ = addonHandler.getCodeAddon().getTranslationsInstance().gettext


#: The first version of Telegram Desktop with these options. An earlier one would
#: take them for something else, and could start a second time.
_MINIMUM_VERSION = (7, 6)

#: What Telegram answered, or what this module puts in its place.
_Reply = dict[str, Any]
_OnReply = Callable[[_Reply], None]
#: The name of an entry in a list of choices, and what it does.
_Entry = tuple[str, Callable[[], None]]

# Telegram itself waits this long for the running Telegram, in seconds, plus up to
# ten to reach it. Wait longer, so that its own report of a problem arrives.
_TIMEOUT = 25
_UPDATE_TIMEOUT = 30
_PROXY_CHECK_TIMEOUT = 50
_FOLDERS_TIMEOUT = 75
# NVDA stops speaking when a window comes to the front, as Telegram's does when a
# dialog of this module closes. Report the result after that, in milliseconds.
_REPLY_DELAY = 200

# This module's own errors, in the place of those from Telegram.
_CANNOT_START = "cannot start"
_NO_ANSWER = "No control response."
_CANNOT_CONNECT = "Could not connect to running Telegram."
_AUTOMATION_DISABLED = "local automation is disabled"

_WORKDIR_OPTIONS = ("--workdir", "-workdir")
# What follows these are files and addresses to open.
_END_OF_OPTIONS = ("--", "-sendpath")

# A proxy link holds a password, so it goes through a pipe and not on the command
# line, which other programs can read. Telegram takes these characters there.
_PROXY_LINK = re.compile(r"[!-:<-~]{1,8192}")

#: The colors of folder tags, in the order of Telegram's numbers for them.
_FOLDER_COLORS = (
	# Translators: A color for a Telegram chat folder.
	_("Red"),
	# Translators: A color for a Telegram chat folder.
	_("Orange"),
	# Translators: A color for a Telegram chat folder.
	_("Purple"),
	# Translators: A color for a Telegram chat folder.
	_("Green"),
	# Translators: A color for a Telegram chat folder.
	_("Cyan"),
	# Translators: A color for a Telegram chat folder.
	_("Blue"),
	# Translators: A color for a Telegram chat folder.
	_("Pink"),
)
_FOLDER_KINDS = {
	# Translators: A kind of chats that a Telegram chat folder includes.
	"contacts": _("contacts"),
	# Translators: A kind of chats that a Telegram chat folder includes.
	"nonContacts": _("non-contacts"),
	# Translators: A kind of chats that a Telegram chat folder includes.
	"groups": _("groups"),
	# Translators: A kind of chats that a Telegram chat folder includes.
	"channels": _("channels"),
	# Translators: A kind of chats that a Telegram chat folder includes.
	"bots": _("bots"),
	# Translators: A kind of chats that a Telegram chat folder leaves out.
	"read": _("read chats"),
	# Translators: A kind of chats that a Telegram chat folder leaves out.
	"muted": _("muted chats"),
	# Translators: A kind of chats that a Telegram chat folder leaves out.
	"archived": _("archived chats"),
}


class Telegram(NamedTuple):
	"""The running Telegram that commands go to."""

	path: str
	processID: int
	version: str


class _Session:
	"""What this module remembers until its plug-in ends.

	Reloading the module makes a new one, so what is still on its way keeps the
	one that it began with.
	"""

	#: Whether the plug-in has ended, so that nothing more may happen.
	stopped = False
	#: Whether a command is waiting for Telegram's answer.
	waiting = False
	#: The dialog of this module that is open.
	dialog: Any | None = None


def stop() -> None:
	"""Drop the answers and dialogs that are still to come, as the plug-in ends."""
	_Session.stopped = True


# Running Telegram's program


def _commandLine(processID: int) -> list[str] | None:
	"""Return the command line of a process, or None if it cannot be read."""
	try:
		if sys.platform == "win32":
			return _windowsCommandLine(processID)
		with open(f"/proc/{processID}/cmdline", "rb") as commandLine:
			return [os.fsdecode(argument) for argument in commandLine.read().split(b"\0")[:-1]]
	except Exception:
		log.debugWarning("Telegram's command line could not be read", exc_info=True)
		return None


def _windowsCommandLine(processID: int) -> list[str] | None:
	class UnicodeString(ctypes.Structure):
		_fields_ = [
			("length", ctypes.c_ushort),
			("maximumLength", ctypes.c_ushort),
			("buffer", ctypes.c_void_p),
		]

	# Libraries of its own, as types set on the shared ones would affect all of NVDA.
	kernel32 = ctypes.WinDLL("kernel32")
	ntdll = ctypes.WinDLL("ntdll")
	shell32 = ctypes.WinDLL("shell32")
	kernel32.OpenProcess.argtypes = (ctypes.c_ulong, ctypes.c_int, ctypes.c_ulong)
	kernel32.OpenProcess.restype = ctypes.c_void_p
	kernel32.CloseHandle.argtypes = (ctypes.c_void_p,)
	kernel32.LocalFree.argtypes = (ctypes.c_void_p,)
	kernel32.LocalFree.restype = ctypes.c_void_p
	query = ntdll.NtQueryInformationProcess
	query.argtypes = (
		ctypes.c_void_p,
		ctypes.c_int,
		ctypes.c_void_p,
		ctypes.c_ulong,
		ctypes.POINTER(ctypes.c_ulong),
	)
	query.restype = ctypes.c_long
	shell32.CommandLineToArgvW.argtypes = (ctypes.c_wchar_p, ctypes.POINTER(ctypes.c_int))
	shell32.CommandLineToArgvW.restype = ctypes.c_void_p

	processQueryLimitedInformation = 0x1000
	processCommandLineInformation = 60
	process = kernel32.OpenProcess(processQueryLimitedInformation, False, processID)
	if not process:
		return None
	try:
		size = ctypes.c_ulong()
		query(process, processCommandLineInformation, None, 0, ctypes.byref(size))
		if not size.value:
			return None
		buffer = ctypes.create_string_buffer(size.value)
		if query(process, processCommandLineInformation, buffer, size, ctypes.byref(size)):
			return None
		string = ctypes.cast(buffer, ctypes.POINTER(UnicodeString)).contents
		if not string.length:
			return None
		text = ctypes.wstring_at(string.buffer, string.length // 2)
	finally:
		kernel32.CloseHandle(process)
	count = ctypes.c_int()
	arguments = shell32.CommandLineToArgvW(text, ctypes.byref(count))
	if not arguments:
		return None
	try:
		return list(ctypes.cast(arguments, ctypes.POINTER(ctypes.c_wchar_p))[: count.value])
	finally:
		kernel32.LocalFree(arguments)


def _workdirArguments(commandLine: Sequence[str] | None) -> list[str] | None:
	"""Return the option for the data folder of the Telegram with this command line.

	A Telegram started with a data folder of its own answers only commands that
	name the same folder. Returns None when the folder cannot be known.
	"""
	if commandLine is None:
		return None
	arguments = iter(commandLine[1:])
	for argument in arguments:
		if argument in _END_OF_OPTIONS:
			break
		name, separator, value = argument.partition("=")
		if name not in _WORKDIR_OPTIONS:
			continue
		if not separator:
			value = next(arguments, "")
		# A relative folder depends on where Telegram was started.
		if sys.platform == "win32":
			isAbsolute = bool(ntpath.splitdrive(value)[0]) and ntpath.isabs(value)
		else:
			isAbsolute = posixpath.isabs(value)
		return ["--workdir", value] if isAbsolute else None
	return []


def _parseReply(output: bytes, errors: bytes) -> _Reply:
	"""Return Telegram's answer, or its plain error in the same form."""
	for stream in (output, errors):
		for line in reversed(stream.decode("utf-8", "replace").splitlines()):
			if not line.startswith("{"):
				continue
			try:
				reply = json.loads(line)
			except ValueError:
				continue
			if isinstance(reply, dict) and isinstance(reply.get("ok"), bool):
				return cast(_Reply, reply)
	return _failure(errors.decode("utf-8", "replace").strip() or _NO_ANSWER)


def _failure(error: str) -> _Reply:
	return {"ok": False, "error": error}


def _execute(telegram: Telegram, arguments: Sequence[str], text: str | None, timeout: int) -> _Reply:
	"""Run Telegram's program with *arguments* and return the answer. This blocks."""
	workdir = _workdirArguments(_commandLine(telegram.processID))
	if workdir is None:
		# Without the folder, the command would go to whichever Telegram uses the usual one.
		return _failure(_CANNOT_CONNECT)
	command = [telegram.path, *arguments, "--json", *workdir]
	try:
		result = subprocess.run(
			command,
			# Without any input, Telegram must not wait for some of NVDA's.
			input=(text or "").encode("utf-8"),
			capture_output=True,
			timeout=timeout,
			creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
		)
	except subprocess.TimeoutExpired:
		return _failure(_NO_ANSWER)
	except OSError:
		log.debugWarning("Telegram's program could not be started", exc_info=True)
		return _failure(_CANNOT_START)
	return _parseReply(result.stdout, result.stderr)


def _send(
	telegram: Telegram,
	arguments: Sequence[str],
	onReply: _OnReply,
	*,
	text: str | None = None,
	timeout: int = _TIMEOUT,
	onError: _OnReply | None = None,
	progress: str | None = None,
) -> None:
	"""Send a command to Telegram, and pass on its answer in NVDA's main thread.

	Errors are reported here, unless *onError* takes them. The first time, the
	user is told about the permission before anything is sent. *progress* is said
	while a command that takes long is on its way.
	"""
	section = config.conf["telegramDesktop"]
	if not section["automationExplained"]:
		_explainAutomation(
			lambda: _send(
				telegram,
				arguments,
				onReply,
				text=text,
				timeout=timeout,
				onError=onError,
				progress=progress,
			),
		)
		return
	if _Session.waiting:
		# Translators: Reported when a command for Telegram is used before the one before it is done.
		ui.message(_("Still waiting for Telegram"))
		return
	session = _Session
	session.waiting = True
	if progress is not None:
		core.callLater(_REPLY_DELAY, ui.message, progress)

	def finish(reply: _Reply) -> None:
		session.waiting = False
		if session.stopped:
			return
		if reply["ok"]:
			onReply(reply)
		elif onError is not None:
			onError(reply)
		else:
			_reportError(reply)

	def run() -> None:
		try:
			reply = _execute(telegram, arguments, text, timeout)
		except Exception:
			log.exception("Telegram's command line interface failed")
			reply = _failure(_NO_ANSWER)
		core.callLater(_REPLY_DELAY, finish, reply)

	threading.Thread(target=run, name="telegramCli", daemon=True).start()


def _errorMessage(error: str) -> str:
	"""Return what to say for an error of Telegram's or of this module."""
	if error.startswith(_AUTOMATION_DISABLED):
		# Translators: Reported when Telegram asks whether other programs may control it. "Enable"
		# is a button of Telegram, which is English in every language, so do not translate it.
		return _(
			"Telegram asks for your permission. Press Tab until you hear Enable, and press Enter."
			" Do the same in the second box, then use the command again",
		)
	if error == "application is locked":
		# Translators: Reported when a command needs Telegram's passcode to be entered first.
		return _("Telegram is locked. Unlock it first")
	if error in (
		"application is not launched",
		"account is not ready",
		"ACCOUNT_NOT_FOUND",
		"ACCOUNT_UNAVAILABLE",
	):
		# Translators: Reported when Telegram is locked, still starting, or has no account.
		return _("Telegram is not ready. Unlock it or log in first")
	if error == _CANNOT_START:
		# Translators: Reported when Telegram's program cannot be run, as in some kinds of packages.
		return _("This installation of Telegram cannot be controlled from the add-on")
	if error == _CANNOT_CONNECT:
		# Translators: Reported when the running Telegram cannot be reached.
		return _("Telegram cannot be reached. It may use a data folder of its own")
	if error == _NO_ANSWER:
		# Translators: Reported when Telegram does not answer a command in time.
		return _("Telegram did not answer")
	if error == "no proxies configured":
		# Translators: Reported when a proxy command is used without any proxy in Telegram.
		return _("No proxies are saved in Telegram")
	if error in ("no such proxy", "proxy list changed"):
		# Translators: Reported when Telegram's proxies are no longer those shown.
		return _("The proxies have changed. Open the list again")
	if error == "proxy check already running":
		# Translators: Reported when Telegram is already testing its proxies.
		return _("Telegram is still checking proxies")
	if error in ("invalid proxy link", "invalid proxy", "unsupported proxy", "incorrect proxy secret"):
		# Translators: Reported when a proxy link cannot be saved in Telegram.
		return _("This is not a proxy link that Telegram can use")
	if error == "theme editor is open":
		# Translators: Reported when the theme cannot be changed as one is being edited in Telegram.
		return _("Close the theme editor in Telegram first")
	if error in (
		"theme path must be an absolute file path",
		"theme file not found",
		"theme file is too large",
		"could not load the theme file",
	):
		# Translators: Reported when Telegram cannot apply the theme in a file.
		return _("Telegram could not use this theme file")
	if error == "disabled":
		# Translators: Reported when Telegram does not update itself, as when it comes from a store.
		return _("This installation of Telegram does not update itself")
	if error == "failed":
		# Translators: Reported when Telegram could not find out whether there is an update.
		return _("Telegram could not check for updates")
	if error in ("REVISION_MISMATCH", "FOLDER_NOT_FOUND", "INVALID_ORDER"):
		# Translators: Reported when Telegram's chat folders are no longer those shown.
		return _("The chat folders have changed. Open the list again")
	if error == "FOLDERS_BUSY":
		# Translators: Reported when Telegram is still saving an earlier change of a chat folder.
		return _("Telegram is still changing the chat folders")
	if error == "INVALID_TITLE":
		# Translators: Reported when the new name of a chat folder is empty or too long.
		return _("The name of a folder can have 1 to 12 characters")
	if error == "PREMIUM_REQUIRED":
		# Translators: Reported when a change of a chat folder is only for subscribers of Telegram Premium.
		return _("This needs Telegram Premium")
	# Translators: Reported for any other problem. {error} is Telegram's own text, in English.
	return _("Telegram reported a problem: {error}").format(error=error)


def _reportError(reply: _Reply) -> None:
	ui.message(_errorMessage(str(reply.get("error", ""))))


# Dialogs


def _showDialog(create: Callable[[Any], Any], onAccept: Callable[[Any], None]) -> None:
	"""Show a dialog, and pass what *onAccept* needs from it once it is accepted.

	*create* makes the dialog with the given parent window. The callback runs when
	the dialog has gone, so that it can show another one.
	"""
	session = _Session

	def run() -> None:
		import gui

		if session.stopped:
			return
		if session.dialog is not None:
			session.dialog.Raise()
			return
		gui.mainFrame.prePopup()
		try:
			dialog = create(gui.mainFrame)
			session.dialog = dialog
			try:
				accepted = dialog.ShowModal() in (wx.ID_OK, wx.ID_YES)
				value = _dialogValue(dialog) if accepted else None
			finally:
				session.dialog = None
				dialog.Destroy()
		finally:
			gui.mainFrame.postPopup()
		if accepted and not session.stopped:
			onAccept(value)

	wx.CallAfter(run)


def _dialogValue(dialog: Any) -> Any:
	if isinstance(dialog, wx.SingleChoiceDialog):
		return dialog.GetSelection()
	if isinstance(dialog, wx.TextEntryDialog):
		return dialog.GetValue()
	if isinstance(dialog, wx.FileDialog):
		return dialog.GetPath()
	return None


def _choose(title: str, prompt: str, entries: Iterable[_Entry], selected: int = 0) -> None:
	"""Show a list, and do what the chosen entry does."""
	choices = tuple(entries)

	def create(parent: Any) -> Any:
		dialog = wx.SingleChoiceDialog(parent, prompt, title, [label for label, _action in choices])
		dialog.SetSelection(selected)
		return dialog

	_showDialog(create, lambda index: choices[index][1]())


def _askText(title: str, prompt: str, value: str, onText: Callable[[str], None]) -> None:
	_showDialog(
		lambda parent: wx.TextEntryDialog(parent, prompt, title, value),
		lambda text: onText(text.strip()),
	)


def _showText(title: str, text: str) -> None:
	_showDialog(lambda parent: wx.MessageDialog(parent, text, title, wx.OK), lambda _value: None)


def _explainAutomation(onContinue: Callable[[], None]) -> None:
	"""Tell the user about the permission, and go on only if they want to.

	Telegram's boxes are in English in every display language, so their words are
	not translated here either.
	"""

	def create(parent: Any) -> Any:
		dialog = wx.MessageDialog(
			parent,
			# Translators: Explains the permission that Telegram asks for. "Local automation", "Enable",
			# "Cancel" and "Not sure" are texts of Telegram, which are English in every language, so do
			# not translate them, except in brackets.
			_(
				"This command uses the command line interface of Telegram Desktop. Telegram asks once whether"
				" other programs may control it.\n"
				"\n"
				"1. After you choose Continue, Telegram shows a box named Local automation.\n"
				"2. Press Tab until you hear Enable, and press Enter. The other buttons are Cancel and Not sure."
				" Their order changes each time, so listen before you press one.\n"
				"3. Telegram asks a second time. Choose Enable again.\n"
				"4. Use the command again.\n"
				"\n"
				"Allow this only if you agree with it: from then on, any program that runs under your user"
				" account can control Telegram, not only this add-on. It could change the proxy, the theme, the"
				" notifications and the chat folders, and read chat IDs and window titles. Telegram 7.6 has no"
				" setting to take the permission back.\n"
				"\n"
				"If you do not want this, choose Cancel here. The other commands of the add-on do not need it.",
			),
			# Translators: The title of the explanation of the permission that Telegram asks for.
			_("Allow the add-on to control Telegram"),
			wx.OK | wx.CANCEL,
		)
		# Translators: The button that goes on to the permission that Telegram asks for.
		dialog.SetOKLabel(_("C&ontinue"))
		return dialog

	def accept(_value: None) -> None:
		config.conf["telegramDesktop"]["automationExplained"] = True
		onContinue()

	_showDialog(create, accept)


# Commands


def isSupported(version: str) -> bool:
	"""Return whether this version of Telegram has the command line interface."""
	match = re.match(r"(\d+)\.(\d+)", version)
	return match is not None and (int(match[1]), int(match[2])) >= _MINIMUM_VERSION


def _state(isOn: object) -> str:
	return _("enabled") if isOn else _("disabled")


def showMenu(telegram: Telegram) -> None:
	"""List everything that can be done in Telegram through its command line interface."""

	def withTelegram(command: Callable[[Telegram], None]) -> Callable[[], None]:
		return lambda: command(telegram)

	_choose(
		# Translators: The title of the list of commands that control Telegram.
		_("Telegram control"),
		# Translators: The prompt of the list of commands that control Telegram.
		_("Choose a command"),
		(
			# Translators: A command in the list of commands that control Telegram.
			(_("Turn notifications on or off"), withTelegram(toggleNotifications)),
			# Translators: A command in the list of commands that control Telegram.
			(_("State of notifications"), withTelegram(reportNotifications)),
			# Translators: A command in the list of commands that control Telegram.
			(_("State of the connection"), withTelegram(reportConnection)),
			# Translators: A command in the list of commands that control Telegram.
			(_("Turn the proxy on or off"), withTelegram(toggleProxy)),
			# Translators: A command in the list of commands that control Telegram.
			(_("Switch to the next proxy"), withTelegram(useNextProxy)),
			# Translators: A command in the list of commands that control Telegram.
			(_("Use the proxy settings of the system"), withTelegram(_useSystemProxy)),
			# Translators: A command in the list of commands that control Telegram. It opens another list.
			(_("Proxies..."), withTelegram(_showProxies)),
			# Translators: A command in the list of commands that control Telegram.
			(_("Current theme"), withTelegram(_reportTheme)),
			# Translators: A command in the list of commands that control Telegram. It asks for a file.
			(_("Apply a theme from a file..."), withTelegram(_applyTheme)),
			# Translators: A command in the list of commands that control Telegram.
			(_("Return to the default theme"), withTelegram(_resetTheme)),
			# Translators: A command in the list of commands that control Telegram. It opens another list.
			(_("Chat folders..."), withTelegram(_showFolders)),
			# Translators: A command in the list of commands that control Telegram.
			(_("Check for updates of Telegram"), withTelegram(_checkForUpdates)),
			# Translators: A command in the list of commands that control Telegram.
			(_("Open Telegram's settings"), withTelegram(_openSettings)),
			(
				# Translators: A command in the list of commands that control Telegram. It explains the permission.
				_("How to allow these commands..."),
				lambda: _explainAutomation(lambda: reportNotifications(telegram)),
			),
		),
	)


def toggleNotifications(telegram: Telegram) -> None:
	_send(
		telegram,
		("--notifications", "toggle"),
		lambda reply: ui.message(
			# Translators: Reported after Telegram's notifications have been turned on.
			_("Notifications on")
			if reply.get("enabled")
			# Translators: Reported after Telegram's notifications have been turned off.
			else _("Notifications off"),
		),
	)


def reportNotifications(telegram: Telegram) -> None:
	_send(
		telegram,
		("--notifications",),
		lambda reply: ui.message(
			# Translators: The state of Telegram's notifications. Each part in braces is "enabled" or "disabled".
			_("Notifications: {notifications}. Sound: {sound}. Flashing taskbar button: {flash}").format(
				notifications=_state(reply.get("enabled")),
				sound=_state(reply.get("sound")),
				flash=_state(reply.get("flash")),
			),
		),
	)


def reportConnection(telegram: Telegram) -> None:
	def report(reply: _Reply) -> None:
		state = str(reply.get("state", ""))
		text = {
			# Translators: The state of Telegram's connection.
			"connected": _("Connected"),
			# Translators: The state of Telegram's connection.
			"connecting": _("Connecting"),
			# Translators: The state of Telegram's connection when it will try again in a moment.
			"waiting": _("Waiting to connect again"),
			# Translators: The state of Telegram's connection.
			"disconnected": _("Not connected"),
		}.get(state, state)
		ui.message(f"{text}. {_proxyMode(reply)}")

	_send(telegram, ("--proxy", "status"), report)


# Proxies


def _proxyMode(reply: _Reply) -> str:
	if reply.get("mode") == "system":
		# Translators: Reported when Telegram uses the proxy settings of the system.
		return _("Proxy settings of the system")
	# Translators: Reported when Telegram uses one of its proxies.
	return _("Proxy on") if reply.get("mode") == "enabled" else _("Proxy off")


def _proxyName(proxy: _Reply) -> str:
	return f"{proxy.get('type')} {proxy.get('host')}:{proxy.get('port')}"


def _proxyState(proxy: _Reply) -> str:
	"""Return what a check found out about a proxy."""
	available = proxy.get("available")
	if available is None:
		# Translators: Reported for a proxy that Telegram has not tested.
		return _("not tested")
	if not available:
		# Translators: Reported for a proxy that does not work.
		return _("unavailable")
	# Translators: Reported for a proxy that works. {time} is the time it takes to answer, in milliseconds.
	return _("available, {time} ms").format(time=proxy.get("ping_ms"))


def _reportSelectedProxy(telegram: Telegram) -> None:
	"""Say which proxy is in use, as Telegram answers a switch with only its number."""

	def report(reply: _Reply) -> None:
		names = [_proxyName(proxy) for proxy in reply.get("proxies", ()) if proxy.get("selected")]
		ui.message(", ".join((_proxyMode(reply), *names)))

	_send(telegram, ("--proxy", "list"), report)


def toggleProxy(telegram: Telegram) -> None:
	_send(telegram, ("--proxy", "toggle"), lambda _reply: _reportSelectedProxy(telegram))


def useNextProxy(telegram: Telegram) -> None:
	_send(telegram, ("--proxy", "next"), lambda _reply: _reportSelectedProxy(telegram))


def _useSystemProxy(telegram: Telegram) -> None:
	_send(
		telegram,
		("--proxy", "system"),
		lambda _reply: ui.message(_("Proxy settings of the system")),
	)


def _showProxies(telegram: Telegram) -> None:
	def show(reply: _Reply) -> None:
		proxies: list[_Reply] = reply.get("proxies", [])
		entries: list[_Entry] = []
		selected = 0
		for index, proxy in enumerate(proxies):
			name = _proxyName(proxy)
			if proxy.get("selected"):
				selected = index
				# Translators: A proxy in the list of Telegram's proxies that is the selected one.
				name = _("{proxy}, selected").format(proxy=name)
			entries.append((name, lambda proxy=proxy: _showProxy(telegram, proxy)))
		if proxies:
			# Translators: A command in the list of Telegram's proxies.
			entries.append((_("Check all proxies"), lambda: _checkProxies(telegram, "all")))
		# Translators: A command in the list of Telegram's proxies. It asks for a link.
		entries.append((_("Add a proxy..."), lambda: _addProxy(telegram)))
		# Translators: The title of the list of Telegram's proxies.
		_choose(_("Proxies"), _proxyMode(reply), entries, selected)

	_send(telegram, ("--proxy", "list"), show)


def _showProxy(telegram: Telegram, proxy: _Reply) -> None:
	number = str(proxy.get("id"))
	_choose(
		_("Proxies"),
		_proxyName(proxy),
		(
			(
				# Translators: A command for one of Telegram's proxies.
				_("Use this proxy"),
				lambda: _send(
					telegram,
					("--proxy", "use", number),
					lambda _reply: _reportSelectedProxy(telegram),
				),
			),
			# Translators: A command for one of Telegram's proxies. It tests whether the proxy works.
			(_("Check this proxy"), lambda: _checkProxies(telegram, number)),
			# Translators: A command for one of Telegram's proxies.
			(_("Remove this proxy"), lambda: _removeProxy(telegram, proxy)),
		),
	)


def _checkProxies(telegram: Telegram, which: str) -> None:
	def report(reply: _Reply) -> None:
		# One proxy is described by the answer itself.
		proxies = reply.get("proxies", (reply,))
		ui.message("; ".join(f"{_proxyName(proxy)}, {_proxyState(proxy)}" for proxy in proxies))

	_send(
		telegram,
		("--proxy", "check", which),
		report,
		timeout=_PROXY_CHECK_TIMEOUT,
		# Translators: Reported when a check of proxies starts, which can take half a minute.
		progress=_("Checking proxies"),
	)


def _addProxy(telegram: Telegram) -> None:
	def add(link: str) -> None:
		if not _PROXY_LINK.fullmatch(link):
			ui.message(_errorMessage("invalid proxy link"))
			return
		_send(
			telegram,
			("--proxy", "add", "-"),
			lambda reply: ui.message(
				# Translators: Reported after a proxy has been saved in Telegram, which does not use it yet.
				_("Proxy saved. To use it, choose it in the list of proxies")
				if reply.get("added")
				# Translators: Reported when a proxy to be added is already in Telegram.
				else _("This proxy is already saved"),
			),
			text=f"{link}\n",
		)

	# Translators: The prompt for the link of a proxy to save in Telegram.
	_askText(_("Proxies"), _("Proxy link, starting with https://t.me/ or tg://"), "", add)


def _removeProxy(telegram: Telegram, proxy: _Reply) -> None:
	_showDialog(
		lambda parent: wx.MessageDialog(
			parent,
			# Translators: Asks before one of Telegram's proxies is removed.
			_("Remove {proxy} from Telegram?").format(proxy=_proxyName(proxy)),
			_("Proxies"),
			wx.YES_NO | wx.NO_DEFAULT,
		),
		lambda _value: _send(
			telegram,
			("--proxy", "remove", str(proxy.get("id"))),
			# Translators: Reported after one of Telegram's proxies has been removed.
			lambda _reply: ui.message(_("Proxy removed")),
		),
	)


# Themes


def _themeName(reply: _Reply) -> str:
	if reply.get("cloud"):
		# Translators: The kind of the current theme when it comes from Telegram's servers.
		return _("cloud theme")
	name = posixpath.basename(str(reply.get("path") or "").replace("\\", "/"))
	# Translators: The name of the current theme when it is the one Telegram starts with.
	return posixpath.splitext(name)[0] or _("default")


def _reportTheme(telegram: Telegram) -> None:
	_send(
		telegram,
		("--theme",),
		lambda reply: ui.message(
			# Translators: The current theme of Telegram. {state} is "enabled" or "disabled".
			_("Theme: {name}. Night mode: {state}").format(
				name=_themeName(reply),
				state=_state(reply.get("night")),
			),
		),
	)


def _applyTheme(telegram: Telegram) -> None:
	# Translators: The kind of files shown when choosing a theme for Telegram.
	files = _("Telegram themes")
	pattern = "*.tdesktop-theme;*.tdesktop-palette"
	_showDialog(
		lambda parent: wx.FileDialog(
			parent,
			# Translators: The title of the dialog for choosing a theme for Telegram.
			_("Apply a theme"),
			wildcard=f"{files} ({pattern})|{pattern}",
			style=wx.FD_OPEN | wx.FD_FILE_MUST_EXIST,
		),
		lambda path: _send(
			telegram,
			("--theme", "apply", path),
			# Translators: Reported after a theme from a file has been applied in Telegram.
			lambda reply: ui.message(_("Theme applied: {name}").format(name=_themeName(reply))),
			onError=lambda reply: _reportThemeError(reply),
		),
	)


def _reportThemeError(reply: _Reply) -> None:
	# Telegram refuses some paths, such as one on a server, before it asks for the file.
	if "tdesktop-palette" in str(reply.get("error")):
		reply = _failure("theme file not found")
	_reportError(reply)


def _resetTheme(telegram: Telegram) -> None:
	_send(
		telegram,
		("--theme", "reset"),
		# Translators: Reported after Telegram has gone back to its own theme.
		lambda _reply: ui.message(_("Default theme restored")),
	)


# Updates and settings


def _checkForUpdates(telegram: Telegram) -> None:
	def report(reply: _Reply) -> None:
		state = str(reply.get("state", ""))
		ui.message(
			{
				# Translators: Reported when an update of Telegram has been downloaded.
				"ready": _("An update is ready. Restart Telegram to install it"),
				# Translators: Reported when there is no update of Telegram.
				"up-to-date": _("Telegram is up to date"),
				# Translators: Reported when an update of Telegram is on its way.
				"downloading": _("Telegram is downloading an update"),
			}.get(state, state),
		)

	_send(telegram, ("--check-for-updates",), report, timeout=_UPDATE_TIMEOUT)


def _openSettings(telegram: Telegram) -> None:
	"""Open Telegram's settings, which needs no permission.

	When this option does not reach the running Telegram, Telegram starts a second
	time. So it is used only when the data folder of the running one is known.
	"""
	workdir = _workdirArguments(_commandLine(telegram.processID))
	try:
		if workdir is None:
			raise OSError("The data folder of Telegram is not known")
		subprocess.Popen(
			[telegram.path, "--settings", *workdir],
			stdin=subprocess.DEVNULL,
			stdout=subprocess.DEVNULL,
			stderr=subprocess.DEVNULL,
			creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
		)
	except OSError:
		log.debugWarning("Telegram's settings could not be opened", exc_info=True)
		# Translators: Reported when the settings of Telegram could not be opened by a command.
		ui.message(_("Unable to open the settings. They are also in Telegram's main menu"))


# Chat folders


def _folderTitle(folder: _Reply) -> str:
	return str(folder.get("title", ""))


def _showFolders(telegram: Telegram) -> None:
	def onError(reply: _Reply) -> None:
		accounts = [str(account) for account in reply.get("accounts", ())]
		if reply.get("error") == "ACCOUNT_REQUIRED" and accounts:
			_chooseAccount(telegram, accounts, [])
		else:
			_reportError(reply)

	_send(
		telegram,
		("--folders", "list"),
		lambda reply: _showFolderList(telegram, reply),
		timeout=_FOLDERS_TIMEOUT,
		onError=onError,
	)


def _chooseAccount(telegram: Telegram, accounts: list[str], replies: list[_Reply]) -> None:
	"""Ask for one of several accounts, which Telegram tells apart only by a number.

	The names of its folders are what lets the user recognise an account, so the
	folders of each are asked for first.
	"""
	if len(replies) < len(accounts):

		def goOn(reply: _Reply) -> None:
			_chooseAccount(telegram, accounts, [*replies, reply])

		_send(
			telegram,
			("--folders", "list", "--account", accounts[len(replies)]),
			goOn,
			timeout=_FOLDERS_TIMEOUT,
		)
		return
	_choose(
		# Translators: The title of the list of Telegram's chat folders.
		_("Chat folders"),
		# Translators: The prompt for one of several accounts in Telegram.
		_("Choose an account by its folders"),
		(
			(
				# Translators: One of several accounts in Telegram, with the names of its chat folders.
				_("Account {number}: {folders}").format(
					number=number,
					folders=", ".join(
						_folderTitle(folder) for folder in reply.get("folders", ()) if folder.get("id")
					)
					# Translators: Said in place of the chat folders of an account that has none.
					or _("no folders"),
				),
				lambda reply=reply: _showFolderList(telegram, reply),
			)
			for number, reply in enumerate(replies, 1)
		),
	)


def _showFolderList(telegram: Telegram, listing: _Reply) -> None:
	entries: list[_Entry] = [
		(_folderTitle(folder), lambda index=index: _showFolder(telegram, listing, index))
		for index, folder in enumerate(listing.get("folders", ()))
	]
	# Translators: A command in the list of Telegram's chat folders. It says how many there can be.
	entries.append((_("Limits of this account"), lambda: _reportLimits(telegram, listing)))
	# Translators: The prompt of the list of Telegram's chat folders.
	_choose(_("Chat folders"), _("Choose a folder"), entries)


def _showFolder(telegram: Telegram, listing: _Reply, index: int) -> None:
	folders: list[_Reply] = listing["folders"]
	folder = folders[index]
	entries: list[_Entry] = []
	if folder.get("id"):
		entries += [
			# Translators: A command for one of Telegram's chat folders. It says which chats are in it.
			(_("Contents..."), lambda: _showText(_folderTitle(folder), _folderContents(folder))),
			# Translators: A command for one of Telegram's chat folders.
			(_("Rename..."), lambda: _renameFolder(telegram, listing, folder)),
			# Translators: A command for one of Telegram's chat folders.
			(_("Change the icon..."), lambda: _changeFolderIcon(telegram, listing, folder)),
			# Translators: A command for one of Telegram's chat folders.
			(_("Change the color..."), lambda: _changeFolderColor(telegram, listing, folder)),
		]
	if len(folders) > 1:
		# Translators: A command for one of Telegram's chat folders. It asks for the new place.
		entries.append((_("Move..."), lambda: _moveFolder(telegram, listing, index)))
	if entries:
		_choose(_("Chat folders"), _folderTitle(folder), entries)
	else:
		# Translators: Reported for the list of all chats when Telegram has no other chat folders.
		ui.message(_("There are no other folders"))


def _folderContents(folder: _Reply) -> str:
	def kinds(field: str) -> str:
		names = [_FOLDER_KINDS.get(kind, kind) for kind, isOn in folder.get(field, {}).items() if isOn]
		# Translators: Said when a chat folder includes or leaves out no kind of chats.
		return ", ".join(names) or _("none")

	counts = folder.get("counts", {})
	lines = [
		# Translators: The kinds of chats in a Telegram chat folder.
		_("Kinds of chats included: {kinds}").format(kinds=kinds("include")),
		# Translators: The kinds of chats left out of a Telegram chat folder.
		_("Kinds of chats left out: {kinds}").format(kinds=kinds("exclude")),
		# Translators: How many chats have been added to a Telegram chat folder one by one.
		_("Chats added one by one: {count}").format(count=counts.get("included", 0)),
		# Translators: How many chats have been left out of a Telegram chat folder one by one.
		_("Chats left out one by one: {count}").format(count=counts.get("excluded", 0)),
		# Translators: How many chats are pinned in a Telegram chat folder.
		_("Pinned chats: {count}").format(count=counts.get("pinned", 0)),
	]
	if folder.get("type") == "shared":
		# Translators: Said of a Telegram chat folder that was shared by a link.
		lines.append(_("This is a shared folder"))
	return "\n".join(lines)


def _changeFolders(telegram: Telegram, listing: _Reply, change: _Reply, report: str) -> None:
	"""Change the folders, unless they are no longer those in *listing*.

	The change goes through a pipe, so that a name may have any characters.
	"""
	batch = {"account": listing.get("account"), "revision": listing.get("revision"), **change}
	_send(
		telegram,
		("--folders", "apply", "-"),
		lambda _reply: ui.message(report),
		text=json.dumps(batch),
		timeout=_FOLDERS_TIMEOUT,
	)


def _updateFolder(telegram: Telegram, listing: _Reply, folder: _Reply, field: str, value: object) -> None:
	_changeFolders(
		telegram,
		listing,
		{"update": [{"id": folder["id"], field: value}]},
		# Translators: Reported after a chat folder of Telegram has a new name, icon or color.
		_("Folder changed"),
	)


def _renameFolder(telegram: Telegram, listing: _Reply, folder: _Reply) -> None:
	_askText(
		_("Chat folders"),
		# Translators: The prompt for the new name of a chat folder of Telegram.
		_("New name, up to 12 characters"),
		_folderTitle(folder),
		lambda title: _updateFolder(telegram, listing, folder, "title", title),
	)


def _changeFolderIcon(telegram: Telegram, listing: _Reply, folder: _Reply) -> None:
	def choose(reply: _Reply) -> None:
		icons: dict[str, str] = reply.get("icons", {})
		names: list[str | None] = [None, *sorted(icons)]
		current = folder.get("icon")
		_choose(
			_("Chat folders"),
			# Translators: The prompt for the icon of a chat folder of Telegram.
			_("Choose an icon"),
			(
				(
					# NVDA says the emoji in the user's language; Telegram's names are English.
					f"{icons[name]} {name}"
					if name is not None
					# Translators: A choice for the icon of a chat folder: the one Telegram takes by itself.
					else _("Automatic"),
					lambda name=name: _updateFolder(telegram, listing, folder, "icon", name),
				)
				for name in names
			),
			names.index(current) if current in names else 0,
		)

	_send(telegram, ("--folders", "icons"), choose, timeout=_FOLDERS_TIMEOUT)


def _changeFolderColor(telegram: Telegram, listing: _Reply, folder: _Reply) -> None:
	colors: list[int | None] = [None, *range(len(_FOLDER_COLORS))]
	current = folder.get("color")
	_choose(
		_("Chat folders"),
		# Translators: The prompt for the color of a chat folder of Telegram.
		_("Choose a color. Colors need Telegram Premium"),
		(
			(
				# Translators: A choice for the color of a chat folder.
				_("No color") if color is None else _FOLDER_COLORS[color],
				lambda color=color: _updateFolder(telegram, listing, folder, "color", color),
			)
			for color in colors
		),
		colors.index(current) if current in colors else 0,
	)


def _moveFolder(telegram: Telegram, listing: _Reply, index: int) -> None:
	folders: list[_Reply] = listing["folders"]
	others = [folder for position, folder in enumerate(folders) if position != index]

	def move(position: int) -> None:
		order = [folder["id"] for folder in others]
		order.insert(position, folders[index]["id"])
		# Translators: Reported after a chat folder of Telegram has been moved.
		_changeFolders(telegram, listing, {"order": order}, _("Folder moved"))

	entries: list[_Entry] = [
		# Translators: A new place for a chat folder of Telegram. {folder} is the name of another folder.
		(_("Before {folder}").format(folder=_folderTitle(folder)), lambda position=position: move(position))
		for position, folder in enumerate(others)
	]
	# Translators: A new place for a chat folder of Telegram.
	entries.append((_("At the end"), lambda: move(len(others))))
	_choose(
		_("Chat folders"),
		# Translators: The prompt for the new place of a chat folder of Telegram. {folder} is its name.
		_("Move {folder}").format(folder=_folderTitle(folders[index])),
		entries,
		index,
	)


def _reportLimits(telegram: Telegram, listing: _Reply) -> None:
	_send(
		telegram,
		("--folders", "limits", "--account", str(listing.get("account"))),
		lambda reply: ui.message(
			# Translators: How many chat folders an account can have, and how many chats each of them.
			_("Up to {folders} folders, with up to {chats} chats in each").format(
				folders=reply.get("maxFolders"),
				chats=reply.get("maxChats"),
			),
		),
		timeout=_FOLDERS_TIMEOUT,
	)
