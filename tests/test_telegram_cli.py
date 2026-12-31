from __future__ import annotations

import importlib.util
import json
import os
from pathlib import Path
import stat
import sys
import tempfile
import textwrap
import types
import unittest
from unittest import mock


MODULE_PATH = Path(__file__).resolve().parents[1] / "addon" / "globalPlugins" / "_telegramCli.py"
CONTINUE = "OK"
CANCEL = "Cancel"
# What Telegram 7.6.0 answers until the user has allowed other programs to control it.
DISABLED = {
	"ok": False,
	"error": "local automation is disabled \u2014 confirm in the Telegram window to enable",
}

# Stands for Telegram's program: it prints the next answer it was given, as Telegram
# does, and writes down what it was asked.
_PROGRAM = """\
	#!{python}
	import json, pathlib, sys
	folder = pathlib.Path({folder!r})
	answers = json.loads((folder / "answers").read_text())
	calls = json.loads((folder / "calls").read_text())
	calls.append([sys.argv[1:], sys.stdin.read()])
	(folder / "calls").write_text(json.dumps(calls))
	answer = answers.pop(0)
	(folder / "answers").write_text(json.dumps(answers))
	if isinstance(answer, str):
		sys.stderr.write(answer + "\\n")
		sys.exit(1)
	stream = sys.stdout if answer["ok"] else sys.stderr
	stream.buffer.write(json.dumps(answer, ensure_ascii=False).encode() + b"\\n")
	sys.exit(3 if answer.get("connected") is False else 0 if answer["ok"] else 1)
"""


class _Dialog:
	"""A dialog that the test answers instead of the user."""

	log: list
	answers: list

	def __init__(self, parent, message, title="", *args, **kwargs):
		self.message = message
		self.title = title
		self.args = args
		self.kwargs = kwargs
		self.destroyed = False

	def ShowModal(self):
		self.log.append(self)
		self.answer = self.answers.pop(0)
		return "cancel" if self.answer == CANCEL else self.accepted

	def SetOKLabel(self, label):
		self.okLabel = label

	def Destroy(self):
		self.destroyed = True

	accepted = "ok"


class _MessageDialog(_Dialog):
	def ShowModal(self):
		result = super().ShowModal()
		return "yes" if result == "ok" and self.args[0] & 4 else result


class _SingleChoiceDialog(_Dialog):
	def __init__(self, parent, message, title, choices):
		super().__init__(parent, message, title)
		self.choices = choices
		self.selection = -1

	def SetSelection(self, selection):
		self.selection = selection

	def GetSelection(self):
		return self.choices.index(self.answer)


class _TextEntryDialog(_Dialog):
	def GetValue(self):
		return self.answer


class _FileDialog(_Dialog):
	def GetPath(self):
		return self.answer


@unittest.skipIf(sys.platform == "win32", "stands for Telegram with a script that Windows cannot run")
class TelegramCliTests(unittest.TestCase):
	def setUp(self):
		folder = tempfile.TemporaryDirectory()
		self.addCleanup(folder.cleanup)
		self.folder = Path(folder.name)
		self.program = self.folder / "Telegram"
		self.program.write_text(
			textwrap.dedent(_PROGRAM).format(python=sys.executable, folder=str(self.folder)),
		)
		self.program.chmod(self.program.stat().st_mode | stat.S_IXUSR)
		self.answer()
		(self.folder / "calls").write_text("[]")

		self.messages = []
		self.replies = []
		self.dialogs = []
		self.dialogAnswers = []
		classes = {
			name: type(name, (base,), {"log": self.dialogs, "answers": self.dialogAnswers})
			for name, base in (
				("MessageDialog", _MessageDialog),
				("SingleChoiceDialog", _SingleChoiceDialog),
				("TextEntryDialog", _TextEntryDialog),
				("FileDialog", _FileDialog),
			)
		}
		wx = types.ModuleType("wx")
		vars(wx).update(classes)
		wx.ID_OK, wx.ID_YES = "ok", "yes"
		wx.OK, wx.CANCEL, wx.YES_NO, wx.NO_DEFAULT = 1, 2, 4, 8
		wx.FD_OPEN = wx.FD_FILE_MUST_EXIST = 0
		wx.CallAfter = lambda function, *args: function(*args)
		core = types.ModuleType("core")
		core.callLater = lambda delay, function, *args: self.replies.append((function, args))
		config = types.ModuleType("config")
		self.section = {"automationExplained": True}
		config.conf = {"telegramDesktop": self.section}
		ui = types.ModuleType("ui")
		ui.message = self.messages.append
		logHandler = types.ModuleType("logHandler")
		logHandler.log = types.SimpleNamespace(
			debugWarning=lambda *args, **kwargs: None,
			exception=lambda *args, **kwargs: self.fail("an exception was logged"),
		)
		addonHandler = types.ModuleType("addonHandler")
		addonHandler.getCodeAddon = lambda: types.SimpleNamespace(
			getTranslationsInstance=lambda: types.SimpleNamespace(gettext=lambda message: message),
		)
		gui = types.ModuleType("gui")
		self.popups = 0

		def popup(change):
			self.popups += change

		gui.mainFrame = types.SimpleNamespace(
			prePopup=lambda: popup(1),
			postPopup=lambda: popup(-1),
		)
		stubs = mock.patch.dict(
			sys.modules,
			{
				"addonHandler": addonHandler,
				"config": config,
				"core": core,
				"gui": gui,
				"logHandler": logHandler,
				"ui": ui,
				"wx": wx,
			},
		)
		stubs.start()
		self.addCleanup(stubs.stop)
		spec = importlib.util.spec_from_file_location("telegram_cli_under_test", MODULE_PATH)
		self.module = importlib.util.module_from_spec(spec)
		assert spec.loader is not None
		spec.loader.exec_module(self.module)
		self.commandLine = ["/usr/bin/Telegram"]
		self.module._commandLine = lambda processID: self.commandLine
		self.telegram = self.module.Telegram(str(self.program), 42, "7.6.0")

	def tearDown(self):
		self.assertEqual(self.popups, 0)
		self.assertTrue(all(dialog.destroyed for dialog in self.dialogs))
		self.assertEqual(self.dialogAnswers, [])

	def answer(self, *answers):
		"""Set what Telegram's program answers from now on."""
		(self.folder / "answers").write_text(json.dumps(answers))

	def choose(self, *labels):
		"""Set how the user answers the dialogs that follow."""
		self.dialogAnswers.extend(labels)

	def wait(self):
		"""Go on as NVDA's main thread does, until nothing is left to do."""
		while self.module._Session.waiting or self.replies:
			while not self.replies:
				for thread in self.module.threading.enumerate():
					if thread.name == "telegramCli":
						thread.join(30)
			function, args = self.replies.pop(0)
			function(*args)

	def calls(self):
		return json.loads((self.folder / "calls").read_text())

	def menu(self, *labels):
		self.choose(*labels)
		self.module.showMenu(self.telegram)
		self.wait()

	# The program

	def test_knows_which_versions_have_the_interface(self):
		for version, expected in (
			("7.6.0.0", True),
			("7.6", True),
			("7.10.1", True),
			("8.0.0", True),
			("7.5.4.0", False),
			("6.9.0", False),
			("", False),
		):
			with self.subTest(version=version):
				self.assertIs(self.module.isSupported(version), expected)

	def test_names_the_data_folder_of_the_running_telegram(self):
		for commandLine, expected in (
			(["Telegram"], []),
			(["Telegram", "-workdir", "/data/a b"], ["--workdir", "/data/a b"]),
			(["Telegram", "-startintray", "--workdir=/data"], ["--workdir", "/data"]),
			(["Telegram", "-workdir", "data"], None),
			(["Telegram", "-workdir"], None),
			(["Telegram", "--", "-workdir", "/data"], []),
			(None, None),
		):
			with self.subTest(commandLine=commandLine):
				self.assertEqual(self.module._workdirArguments(commandLine), expected)

	def test_reads_absolute_windows_data_folders(self):
		with mock.patch.object(self.module.sys, "platform", "win32"):
			for folder, expected in (
				("D:\\Telegram", ["--workdir", "D:\\Telegram"]),
				("\\\\server\\share\\Telegram", ["--workdir", "\\\\server\\share\\Telegram"]),
				("Telegram", None),
				("D:Telegram", None),
				("\\Telegram", None),
			):
				with self.subTest(folder=folder):
					self.assertEqual(
						self.module._workdirArguments(["Telegram.exe", "-workdir", folder]), expected
					)

	@unittest.skipUnless(sys.platform == "linux", "reads /proc")
	def test_reads_the_command_line_of_a_process(self):
		del self.module._commandLine
		spec = self.module.__spec__
		spec.loader.exec_module(self.module)
		self.assertEqual(self.module._commandLine(os.getpid())[0], sys.orig_argv[0])
		self.assertIsNone(self.module._commandLine(2**30))

	def test_sends_commands_to_a_telegram_with_its_own_data_folder(self):
		self.commandLine = ["Telegram", "-workdir", "/data"]
		self.answer({"ok": True, "enabled": True, "sound": True, "flash": False, "changed": True})
		self.module.toggleNotifications(self.telegram)
		self.wait()
		self.assertEqual(self.calls(), [[["--notifications", "toggle", "--json", "--workdir", "/data"], ""]])
		self.assertEqual(self.messages, ["Notifications on"])

	def test_sends_nothing_when_the_data_folder_is_not_known(self):
		# Without the folder, the command could change another Telegram that is running.
		for commandLine in (None, ["Telegram", "-workdir", "data"]):
			with self.subTest(commandLine=commandLine):
				self.messages.clear()
				self.commandLine = commandLine
				self.answer({"ok": True, "enabled": True, "sound": True, "flash": False, "changed": True})
				self.module.toggleNotifications(self.telegram)
				self.wait()
				self.assertEqual(self.calls(), [])
				self.assertEqual(
					self.messages, ["Telegram cannot be reached. It may use a data folder of its own"]
				)

	def test_reports_problems_in_the_users_language(self):
		for error, message in (
			(
				"Could not connect to running Telegram.",
				"Telegram cannot be reached. It may use a data folder of its own",
			),
			("No control response.", "Telegram did not answer"),
			("", "Telegram did not answer"),
			({"ok": False, "error": "application is locked"}, "Telegram is locked. Unlock it first"),
			({"ok": False, "error": "FLOOD"}, "Telegram reported a problem: FLOOD"),
		):
			with self.subTest(error=error):
				self.messages.clear()
				self.answer(error)
				self.module.toggleNotifications(self.telegram)
				self.wait()
				self.assertEqual(self.messages, [message])

	def test_reports_a_program_that_cannot_be_started(self):
		self.module.toggleNotifications(self.telegram._replace(path="/app/bin/Telegram"))
		self.wait()
		self.assertEqual(
			self.messages, ["This installation of Telegram cannot be controlled from the add-on"]
		)

	def test_gives_up_when_the_program_does_not_end(self):
		self.program.write_text("#!/bin/sh\nexec sleep 30\n")
		reply = self.module._execute(self.telegram, ("--theme",), None, 0.2)
		self.assertEqual(reply, {"ok": False, "error": "No control response."})

	def test_sends_one_command_at_a_time(self):
		self.answer({"ok": True, "enabled": False, "sound": True, "flash": True, "changed": True})
		self.module.toggleNotifications(self.telegram)
		self.module.toggleNotifications(self.telegram)
		self.wait()
		self.assertEqual(self.messages, ["Still waiting for Telegram", "Notifications off"])
		self.assertEqual(len(self.calls()), 1)

	def test_an_answer_after_the_end_does_nothing(self):
		# With several accounts, each answer leads to another command and then to a dialog.
		self.answer({"ok": False, "error": "ACCOUNT_REQUIRED", "accounts": ["7", "8"]}, self.FOLDERS)
		self.choose("Chat folders...")
		self.module.showMenu(self.telegram)
		self.module.stop()
		# NVDA reloads this module when it reloads its plug-ins.
		self.module.__spec__.loader.exec_module(self.module)
		for thread in self.module.threading.enumerate():
			if thread.name == "telegramCli":
				thread.join(30)
		self.wait()
		self.assertEqual(len(self.calls()), 1)
		self.assertEqual(len(self.dialogs), 1)
		self.assertEqual(self.messages, [])

		self.module._commandLine = lambda processID: self.commandLine
		self.answer({"ok": True, "enabled": True, "sound": True, "flash": True, "changed": True})
		self.module.toggleNotifications(self.telegram)
		self.wait()
		self.assertEqual(self.messages, ["Notifications on"])

	def test_a_dialog_still_to_be_shown_at_the_end_is_not(self):
		queued = []
		self.module.wx.CallAfter = lambda function, *args: queued.append(function)
		self.module.showMenu(self.telegram)
		self.module.stop()
		queued.pop()()
		self.assertEqual(self.dialogs, [])

	def test_a_dialog_open_at_the_end_does_nothing_more(self):
		self.choose("Turn notifications on or off")
		show = self.module.wx.SingleChoiceDialog.ShowModal

		def showAndStop(dialog):
			self.module.stop()
			return show(dialog)

		self.module.wx.SingleChoiceDialog.ShowModal = showAndStop
		self.module.showMenu(self.telegram)
		self.wait()
		self.assertEqual(self.calls(), [])

	# The permission

	def test_explains_the_permission_before_anything_is_sent(self):
		self.section["automationExplained"] = False
		self.choose(CANCEL)
		self.module.toggleNotifications(self.telegram)
		self.wait()
		self.assertEqual(self.calls(), [])
		self.assertFalse(self.section["automationExplained"])
		self.assertIn("any program that runs under your user account", self.dialogs[0].message)

	def test_guides_through_the_permission_once(self):
		self.section["automationExplained"] = False
		self.answer(DISABLED, {"ok": True, "enabled": True, "sound": True, "flash": True, "changed": True})
		self.choose(CONTINUE)
		self.module.toggleNotifications(self.telegram)
		self.wait()
		self.assertEqual(len(self.dialogs), 1)
		self.assertEqual(self.dialogs[0].okLabel, "C&ontinue")
		self.assertTrue(self.messages[0].startswith("Telegram asks for your permission."))
		# Each command opens Telegram's box again, so none is repeated without the user.
		self.assertEqual(len(self.calls()), 1)

		self.module.toggleNotifications(self.telegram)
		self.wait()
		self.assertEqual(len(self.dialogs), 1)
		self.assertEqual(self.messages[1:], ["Notifications on"])

	def test_explains_the_permission_again_on_request(self):
		self.menu("How to allow these commands...", CANCEL)
		self.assertEqual(self.calls(), [])
		self.answer(DISABLED)
		self.menu("How to allow these commands...", CONTINUE)
		self.assertEqual(self.calls(), [[["--notifications", "--json"], ""]])

	# Commands

	def test_reports_states(self):
		for label, answer, arguments, message in (
			(
				"State of notifications",
				{"ok": True, "enabled": True, "sound": False, "flash": True, "changed": False},
				["--notifications"],
				"Notifications: enabled. Sound: disabled. Flashing taskbar button: enabled",
			),
			(
				"State of the connection",
				{"ok": True, "connected": False, "state": "waiting", "mode": "enabled"},
				["--proxy", "status"],
				"Waiting to connect again. Proxy on",
			),
			(
				"Current theme",
				{"ok": True, "path": ":/gui/night.tdesktop-theme", "embedded": True, "night": True},
				["--theme"],
				"Theme: night. Night mode: enabled",
			),
			(
				"Current theme",
				{"ok": True, "path": "", "embedded": False, "night": False},
				["--theme"],
				"Theme: default. Night mode: disabled",
			),
			(
				"Check for updates of Telegram",
				{"ok": True, "state": "up-to-date"},
				["--check-for-updates"],
				"Telegram is up to date",
			),
			(
				"Check for updates of Telegram",
				{"ok": False, "error": "disabled"},
				["--check-for-updates"],
				"This installation of Telegram does not update itself",
			),
		):
			with self.subTest(label=label, message=message):
				self.answer(answer)
				self.menu(label)
				self.assertEqual(self.calls()[-1], [[*arguments, "--json"], ""])
				self.assertEqual(self.messages[-1], message)

	def test_changes_the_theme(self):
		self.answer(
			{"ok": True, "path": "C:\\Themes\\blue.tdesktop-theme"},
			"Use a local .tdesktop-theme or .tdesktop-palette file. Try --theme --help.",
			{"ok": True, "path": "", "changed": True},
		)
		self.menu("Apply a theme from a file...", "C:\\Themes\\blue.tdesktop-theme")
		self.menu("Apply a theme from a file...", "\\\\server\\blue.tdesktop-theme")
		self.menu("Return to the default theme")
		self.assertEqual(
			self.messages,
			["Theme applied: blue", "Telegram could not use this theme file", "Default theme restored"],
		)
		self.assertEqual(
			self.calls()[0][0], ["--theme", "apply", "C:\\Themes\\blue.tdesktop-theme", "--json"]
		)

	def test_opens_the_settings_only_of_the_running_telegram(self):
		for commandLine, expected in (
			(["Telegram"], ["--settings"]),
			(["Telegram", "-workdir", "/data"], ["--settings", "--workdir", "/data"]),
			(["Telegram", "-workdir", "data"], None),
			(None, None),
		):
			with self.subTest(commandLine=commandLine):
				self.commandLine = commandLine
				self.messages.clear()
				with mock.patch.object(self.module.subprocess, "Popen") as start:
					self.menu("Open Telegram's settings")
				if expected is None:
					start.assert_not_called()
					self.assertEqual(len(self.messages), 1)
				else:
					self.assertEqual(start.call_args[0][0], [str(self.program), *expected])

	# Proxies

	PROXIES = {
		"ok": True,
		"mode": "enabled",
		"enabled": True,
		"proxies": [
			{"id": 0, "type": "socks5", "host": "one", "port": 1080, "selected": False},
			{"id": 1, "type": "mtproto", "host": "two", "port": 443, "selected": True},
		],
	}

	def test_says_which_proxy_is_used_after_a_switch(self):
		for label, arguments in (
			("Turn the proxy on or off", ["--proxy", "toggle"]),
			("Switch to the next proxy", ["--proxy", "next"]),
		):
			self.answer({"ok": True, "selected": 1}, self.PROXIES)
			self.menu(label)
			self.assertEqual(self.calls()[-2][0], [*arguments, "--json"])
			self.assertEqual(self.messages[-1], "Proxy on, mtproto two:443")
		self.answer({"ok": False, "error": "no proxies configured"})
		self.menu("Switch to the next proxy")
		self.assertEqual(self.messages[-1], "No proxies are saved in Telegram")

	def test_uses_and_removes_a_proxy_of_the_list(self):
		self.answer(self.PROXIES, {"ok": True, "selected": 0}, self.PROXIES)
		self.menu("Proxies...", "socks5 one:1080", "Use this proxy")
		self.assertEqual(self.dialogs[1].choices[1], "mtproto two:443, selected")
		self.assertEqual(self.dialogs[1].selection, 1)
		self.assertEqual(self.calls()[1][0], ["--proxy", "use", "0", "--json"])

		self.answer(self.PROXIES)
		self.menu("Proxies...", "mtproto two:443, selected", "Remove this proxy", CANCEL)
		self.assertEqual(self.calls()[-1][0], ["--proxy", "list", "--json"])
		self.answer(self.PROXIES, {"ok": True, "removed": 1})
		self.menu("Proxies...", "mtproto two:443, selected", "Remove this proxy", "Yes")
		self.assertEqual(self.calls()[-1][0], ["--proxy", "remove", "1", "--json"])
		self.assertEqual(self.messages[-1], "Proxy removed")

	def test_checks_proxies(self):
		first, second = self.PROXIES["proxies"]
		checked = [{**first, "available": True, "ping_ms": 35}, {**second, "available": False}]
		self.answer(self.PROXIES, {"ok": True, "available": True, "proxies": checked})
		self.menu("Proxies...", "Check all proxies")
		self.assertEqual(
			self.messages,
			["Checking proxies", "socks5 one:1080, available, 35 ms; mtproto two:443, unavailable"],
		)
		self.answer(self.PROXIES, {"ok": True, **first, "available": None})
		self.menu("Proxies...", "socks5 one:1080", "Check this proxy")
		self.assertEqual(self.calls()[-1][0], ["--proxy", "check", "0", "--json"])
		self.assertEqual(self.messages[-1], "socks5 one:1080, not tested")

	def test_adds_a_proxy_without_showing_its_link_to_other_programs(self):
		empty = {"ok": True, "mode": "disabled", "enabled": False, "proxies": []}
		link = "https://t.me/proxy?server=example.com&port=443&secret=abc"
		self.answer(empty, {"ok": True, "id": 0, "added": True})
		self.menu("Proxies...", "Add a proxy...", f" {link}\n")
		self.assertEqual(self.dialogs[1].choices, ["Add a proxy..."])
		self.assertEqual(self.calls()[-1], [["--proxy", "add", "-", "--json"], f"{link}\n"])
		for bad in ("", "tg://proxy?a b", "tg://proxy;"):
			self.answer(empty)
			self.menu("Proxies...", "Add a proxy...", bad)
			self.assertEqual(self.messages[-1], "This is not a proxy link that Telegram can use")

	# Chat folders

	FOLDERS = {
		"ok": True,
		"account": "7",
		"revision": "abc",
		"folders": [
			{"id": 0, "type": "default", "title": "All Chats"},
			{
				"id": 3,
				"type": "shared",
				"title": "Work",
				"icon": "work",
				"color": 2,
				"include": {"contacts": True, "bots": False, "groups": True},
				"exclude": {"read": False, "muted": True},
				"counts": {"included": 4, "excluded": 1, "pinned": 2},
			},
			{"id": 5, "type": "regular", "title": "News", "icon": None, "color": None},
		],
	}
	APPLIED = {"ok": True, "applied": [3], "unchanged": False}

	def lastBatch(self):
		arguments, text = self.calls()[-1]
		self.assertEqual(arguments, ["--folders", "apply", "-", "--json"])
		batch = json.loads(text)
		self.assertEqual((batch.pop("account"), batch.pop("revision")), ("7", "abc"))
		return batch

	def test_changes_a_folder(self):
		for command, answers, value, change in (
			("Rename...", (), ' "-Ünï" ', {"title": '"-Ünï"'}),
			(
				"Change the icon...",
				({"ok": True, "icons": {"work": "💼", "cat": "🐱"}},),
				"🐱 cat",
				{"icon": "cat"},
			),
			("Change the icon...", ({"ok": True, "icons": {"work": "💼"}},), "Automatic", {"icon": None}),
			("Change the color...", (), "Red", {"color": 0}),
			("Change the color...", (), "No color", {"color": None}),
		):
			with self.subTest(change=change):
				self.answer(self.FOLDERS, *answers, self.APPLIED)
				self.menu("Chat folders...", "Work", command, value)
				self.assertEqual(self.lastBatch(), {"update": [{"id": 3, **change}]})
				self.assertEqual(self.messages[-1], "Folder changed")

	def test_starts_at_what_a_folder_has_now(self):
		self.answer(self.FOLDERS, {"ok": True, "icons": {"work": "💼", "cat": "🐱"}})
		self.menu("Chat folders...", "Work", "Change the icon...", CANCEL)
		self.assertEqual(self.dialogs[-1].choices, ["Automatic", "🐱 cat", "💼 work"])
		self.assertEqual(self.dialogs[-1].selection, 2)
		self.answer(self.FOLDERS)
		self.menu("Chat folders...", "Work", "Change the color...", CANCEL)
		self.assertEqual(self.dialogs[-1].choices[self.dialogs[-1].selection], "Purple")

	def test_moves_a_folder(self):
		for title, place, order in (
			("News", "Before Work", [0, 5, 3]),
			("Work", "At the end", [0, 5, 3]),
			("News", "Before All Chats", [5, 0, 3]),
			("All Chats", "Before News", [3, 0, 5]),
		):
			with self.subTest(title=title, place=place):
				self.answer(self.FOLDERS, self.APPLIED)
				self.menu("Chat folders...", title, "Move...", place)
				self.assertEqual(self.lastBatch(), {"order": order})

	def test_reports_why_a_folder_cannot_be_changed(self):
		for error, message in (
			("REVISION_MISMATCH", "The chat folders have changed. Open the list again"),
			("PREMIUM_REQUIRED", "This needs Telegram Premium"),
			("INVALID_TITLE", "The name of a folder can have 1 to 12 characters"),
		):
			self.answer(self.FOLDERS, {"ok": False, "error": error})
			self.menu("Chat folders...", "Work", "Rename...", "Job")
			self.assertEqual(self.messages[-1], message)

	def test_tells_what_is_in_a_folder(self):
		self.answer(self.FOLDERS)
		self.menu("Chat folders...", "Work", "Contents...", CONTINUE)
		self.assertEqual(
			self.dialogs[-1].message.splitlines(),
			[
				"Kinds of chats included: contacts, groups",
				"Kinds of chats left out: muted chats",
				"Chats added one by one: 4",
				"Chats left out one by one: 1",
				"Pinned chats: 2",
				"This is a shared folder",
			],
		)

	def test_all_chats_can_only_be_moved(self):
		self.answer(self.FOLDERS)
		self.menu("Chat folders...", "All Chats", CANCEL)
		self.assertEqual(self.dialogs[-1].choices, ["Move..."])
		self.answer({**self.FOLDERS, "folders": self.FOLDERS["folders"][:1]})
		self.menu("Chat folders...", "All Chats")
		self.assertEqual(self.messages, ["There are no other folders"])

	def test_tells_several_accounts_apart_by_their_folders(self):
		other = {"ok": True, "account": "8", "revision": "def", "folders": self.FOLDERS["folders"][:1]}
		self.answer(
			{"ok": False, "error": "ACCOUNT_REQUIRED", "accounts": ["7", "8"]},
			self.FOLDERS,
			other,
			{"ok": True, "account": "8", "maxFolders": 10, "maxChats": 100},
		)
		self.menu("Chat folders...", "Account 2: no folders", "Limits of this account")
		self.assertEqual(self.dialogs[1].choices, ["Account 1: Work, News", "Account 2: no folders"])
		self.assertEqual(self.calls()[1][0], ["--folders", "list", "--account", "7", "--json"])
		self.assertEqual(self.calls()[-1][0], ["--folders", "limits", "--account", "8", "--json"])
		self.assertEqual(self.messages, ["Up to 10 folders, with up to 100 chats in each"])


if __name__ == "__main__":
	unittest.main()
