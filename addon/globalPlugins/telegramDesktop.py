# A part of Telegram Desktop Accessibility for NVDA
# Copyright (C) 2026 Ken Chang
# This file is covered by the GNU General Public License.
# See the file COPYING.txt for more details.

"""This add-on's user-assignable Telegram commands.

The commands live in a global plug-in rather than in the app module for two
reasons. NVDA offers an app module's commands in the Input Gestures dialog only
when the dialog was opened from that application, and it drops them entirely
when UnigramPlus or another add-on wins the shared ``appModules/telegram.py``
lookup. A global plug-in is always running, so NVDA always lists these commands
and the user can always reassign them.
"""

from __future__ import annotations

from collections.abc import Callable
import importlib
import ntpath
from types import ModuleType
from typing import TYPE_CHECKING, cast

import addonHandler
import api
import config
import globalPluginHandler
import globalVars
from gui import guiHelper
from gui.settingsDialogs import NVDASettingsDialog, SettingsPanel
from logHandler import log
import scriptHandler
from scriptHandler import script
import ui
import wx


if TYPE_CHECKING:
	import inputCore


addonHandler.initTranslation()

_TELEGRAM_APP_NAME = "telegram"
_TELEGRAM_PRODUCT_NAME = "telegram desktop"
_TELEGRAM_EXECUTABLE_NAME = "telegram.exe"
_UNIGRAM_IDENTIFIER = "unigram"
# Linux distributions name the executable one of these.
_TELEGRAM_LINUX_NAMES = ("telegram", "telegram-desktop")

_codeAddon: addonHandler.Addon = addonHandler.getCodeAddon()

# Resolve this add-on's module by its qualified owner, bypassing the shared
# appModules/telegram.py lookup that UnigramPlus or another add-on may win.
_telegramModule: ModuleType = _codeAddon.loadModule("appModules.telegram")
_telegramModule = importlib.reload(_telegramModule)
# The commands that go through Telegram's own command line interface.
_cliModule: ModuleType = _codeAddon.loadModule("globalPlugins._telegramCli")
_cliModule = importlib.reload(_cliModule)

#: The Input Gestures category these commands are grouped under.
ADDON_SUMMARY: str = cast(str, _codeAddon.manifest["summary"])

config.conf.spec[_telegramModule.CONFIG_SECTION] = _telegramModule.CONFIG_SPEC


def _addonConfig() -> config.AggregatedSection:
	return config.conf[_telegramModule.CONFIG_SECTION]


def _normalizedAppModuleAttribute(appModule: object, name: str) -> str:
	"""Return a case-insensitive app-module attribute, or an empty value."""
	try:
		return str(getattr(appModule, name, "") or "").casefold()
	except Exception:
		return ""


def _isTelegramObject(obj: object) -> bool:
	"""Return whether *obj* belongs to the official Telegram Desktop process.

	Unigram also registers as ``telegram`` with NVDA.  Do not let that shared
	app name alone grant this global plug-in ownership of its gestures or UIA
	objects: Telegram Desktop's PE metadata identifies the product and its
	executable independently, without traversing the UIA tree.
	"""
	try:
		appModule = obj.appModule
	except Exception:
		return False

	appName = _normalizedAppModuleAttribute(appModule, "appName")
	if appName not in _TELEGRAM_LINUX_NAMES:
		return False

	productName = _normalizedAppModuleAttribute(appModule, "productName")
	appPath = _normalizedAppModuleAttribute(appModule, "appPath")
	if _UNIGRAM_IDENTIFIER in productName or _UNIGRAM_IDENTIFIER in appPath:
		return False

	if appPath.startswith("/"):
		# A Linux program has no product information; its name was checked above.
		return True

	return (
		appName == _TELEGRAM_APP_NAME
		and productName == _TELEGRAM_PRODUCT_NAME
		and ntpath.basename(appPath) == _TELEGRAM_EXECUTABLE_NAME
	)


def _foregroundObject() -> object | None:
	try:
		return api.getForegroundObject()
	except Exception:
		return None


def _telegramIsInForeground() -> bool:
	"""Return whether Telegram owns the foreground, failing closed if unreadable."""
	return _isTelegramObject(_foregroundObject())


def _passGestureToApplication(gesture: "inputCore.InputGesture") -> None:
	"""Let the focused application receive a gesture this add-on will not act on.

	These commands are bound globally so that NVDA can list them in the Input
	Gestures dialog at any time. Outside Telegram they must therefore behave as
	if the add-on had never claimed the keystroke.
	"""
	try:
		gesture.send()
	except Exception:
		# Only keyboard gestures can be sent on to the application.
		log.debugWarning("Telegram command could not pass its gesture through", exc_info=True)


def _runCliCommand(command: Callable[[object], None], gesture: "inputCore.InputGesture") -> None:
	"""Run a command that uses the command line interface of the Telegram in front."""
	if not _telegramIsInForeground():
		_passGestureToApplication(gesture)
		return
	if globalVars.appArgs.secure:
		# These commands run a program and open files, which NVDA must not do there.
		return
	version = _telegramModule._telegramVersion()
	if not _cliModule.isSupported(version):
		# Translators: Reported when a command needs a newer version of Telegram.
		ui.message(_("This needs Telegram Desktop 7.6 or later"))
		return
	appModule = _foregroundObject().appModule
	command(_cliModule.Telegram(str(appModule.appPath), appModule.processID, version))


def _runNVDACommandInstead(plugin: object, gesture: "inputCore.InputGesture") -> None:
	"""Run the command NVDA has for a gesture this plug-in gives up, or pass it on.

	A gesture the user assigned in the Input Gestures dialog reaches this
	plug-in without ``getScript`` being asked. Left Arrow is also NVDA's own
	caret command, and sending the bare key would move the caret without NVDA
	reading what it moved over, so NVDA's lookup is repeated without this
	plug-in instead.
	"""
	try:
		globalMapScripts = scriptHandler.getGlobalMapScripts(gesture)
		for obj, filterFunc in scriptHandler._yieldObjectsForFindScript(gesture):  # pyright: ignore[reportPrivateUsage]
			if obj is None or obj is plugin:
				continue
			func = scriptHandler._getObjScript(obj, gesture, globalMapScripts)  # pyright: ignore[reportPrivateUsage]
			if filterFunc is not None:
				func = filterFunc(func, obj, gesture)
			if func:
				func(gesture)
				return
	except Exception:
		# NVDA's lookup is internal and may change; the bare key is the fallback.
		log.debugWarning("Telegram could not find NVDA's own command for a gesture", exc_info=True)
	_passGestureToApplication(gesture)


class TelegramSettingsPanel(SettingsPanel):
	"""This add-on's category in NVDA's Settings dialog."""

	title = ADDON_SUMMARY

	def makeSettings(self, settingsSizer: wx.BoxSizer) -> None:
		helper = guiHelper.BoxSizerHelper(self, sizer=settingsSizer)
		module = _telegramModule
		# Each choice with the values it stands for, and each check box, by setting.
		self._choices: dict[str, tuple[wx.Choice, tuple[str, ...]]] = {}
		self._checkBoxes: dict[str, wx.CheckBox] = {}
		self._addChoice(
			helper,
			module.REPLY_READING,
			# Translators: A setting in the Telegram Desktop Accessibility category of NVDA's Settings.
			_("Read &replies:"),
			(
				# Translators: A way to read replies: Telegram's own, which this add-on leaves as it is.
				(module.REPLY_READING_TELEGRAM, _("Telegram's default (unchanged)")),
				# Translators: A way to read replies, without the message they answer.
				(module.REPLY_READING_UNIGRAM, _("Like Unigram: the reply only")),
				# Translators: A way to read replies, followed by the message they answer.
				(module.REPLY_READING_LINE_MR, _("Like LINE MR: the reply, then the original message")),
			),
		)
		self._addChoice(
			helper,
			module.SENDER_NAMES,
			# Translators: A setting for which messages say the name of their sender.
			_("Say the sender's name in:"),
			(
				# Translators: The sender's name is said in every message.
				(module.SENDER_NAMES_ALL, _("In all messages")),
				# Translators: The sender's name is said in the user's own messages.
				(module.SENDER_NAMES_SENT, _("Only in sent messages")),
				# Translators: The sender's name is said in messages from others.
				(module.SENDER_NAMES_RECEIVED, _("Only in received messages")),
				# Translators: The sender's name is not said, except for the members of a group.
				(module.SENDER_NAMES_NONE, _("Do not say at all")),
			),
		)
		# Translators: A setting to replace Telegram's word for the sender of the user's own messages.
		self._addCheckBox(helper, module.SAY_YOU, _('Say "You" instead of "Me" for your own messages'))
		# Translators: A setting to leave Telegram's "Seen" out of messages. "Not seen" is still said.
		self._addCheckBox(helper, module.OMIT_SEEN, _('Omit "Seen" from messages'))
		self._addCheckBox(
			helper,
			module.TEXT_BEFORE_MEDIA,
			# Translators: A setting to read the caption of a photo or file before its type, size and so on.
			_("Read the text of a message before its media details"),
		)
		self._addCheckBox(
			helper,
			module.OMIT_CHAT_STATUS,
			# Translators: A setting to leave the delivery state out of the chat list.
			_('Omit "Received" and "Seen" from the chat list'),
		)
		self._addChoice(
			helper,
			module.CHAT_TYPE_POSITION,
			# Translators: A setting for where the chat list says a chat's type, such as "Group".
			_("Speak the type of chat in the chat list:"),
			(
				# Translators: The type of a chat is said before its name.
				(module.CHAT_TYPE_BEFORE_NAME, _("Before chat name")),
				# Translators: The type of a chat is said after its name.
				(module.CHAT_TYPE_AFTER_NAME, _("After chat name")),
				# Translators: The type of a chat is not said.
				(module.CHAT_TYPE_NOT_SAID, _("Do not speak chat type")),
			),
		)
		# Translators: A setting to say in the chat list that a chat is muted.
		self._addCheckBox(helper, module.SAY_MUTED_CHATS, _("Announce muted chats in the chat list"))
		# Translators: A setting to read each message that arrives in the open chat, wherever the focus is in Telegram.
		self._addCheckBox(
			helper, module.READ_NEW_MESSAGES, _("Read new messages in the open chat as they arrive")
		)
		# Translators: A setting to play a sound once a message of the user's own in the open chat has been sent.
		self._addCheckBox(helper, module.PLAY_SENT_SOUND, _("Play a sound when a message is sent"))
		self._addCheckBox(
			helper,
			module.OMIT_LIST_NAMES,
			# Translators: A setting to leave out the names of the two lists when focus moves into them.
			_("Omit the names of the chat list and message list when entering them"),
		)

	def _addChoice(
		self,
		helper: guiHelper.BoxSizerHelper,
		setting: str,
		label: str,
		options: tuple[tuple[str, str], ...],
	) -> None:
		values = tuple(value for value, _optionLabel in options)
		choice: wx.Choice = helper.addLabeledControl(
			label,
			wx.Choice,
			choices=[optionLabel for _value, optionLabel in options],
		)
		choice.SetSelection(values.index(_addonConfig()[setting]))
		self._choices[setting] = (choice, values)

	def _addCheckBox(self, helper: guiHelper.BoxSizerHelper, setting: str, label: str) -> None:
		checkBox: wx.CheckBox = helper.addItem(wx.CheckBox(self, label=label))
		checkBox.SetValue(_addonConfig()[setting])
		self._checkBoxes[setting] = checkBox

	def onSave(self) -> None:
		section = _addonConfig()
		for setting, (choice, values) in self._choices.items():
			section[setting] = values[choice.GetSelection()]
		for setting, checkBox in self._checkBoxes.items():
			section[setting] = checkBox.GetValue()


class GlobalPlugin(globalPluginHandler.GlobalPlugin):
	"""Own this add-on's commands so NVDA can reassign them at any time."""

	scriptCategory = ADDON_SUMMARY

	def __init__(self) -> None:
		super().__init__()
		NVDASettingsDialog.categoryClasses.append(TelegramSettingsPanel)
		_telegramModule.watchMessages(_telegramIsInForeground)

	def terminate(self) -> None:
		_telegramModule.stopWatchingMessages()
		_cliModule.stop()
		try:
			NVDASettingsDialog.categoryClasses.remove(TelegramSettingsPanel)
		except ValueError:
			pass
		super().terminate()

	def getScript(self, gesture: "inputCore.InputGesture") -> object | None:
		"""Only claim built-in gestures while Telegram Desktop is foreground.

		Calling ``gesture.send()`` after this plug-in has won lookup only forwards
		the key to Windows; it does not restart NVDA's script lookup for an app
		module such as UnigramPlus.  Returning ``None`` here lets NVDA continue to
		that app module naturally.  The checks inside each command remain needed
		for user gesture-map assignments, which NVDA resolves before this method.
		"""
		if not _telegramIsInForeground():
			return None
		script = super().getScript(gesture)
		if (
			script in (self.script_reportReplyQuote, self.script_replyToMessage)
			and not _telegramModule.isOnMessage()
		) or (
			(script == self.script_editMessage and not _telegramModule.canEditMessage())
			or (script == self.script_saveMessageFile and not _telegramModule.canSaveMessageFile())
			or (script == self.script_showMessageFile and not _telegramModule.canShowMessageFile())
		):
			# These keys type, move the caret, press a control, delete or do something of
			# Telegram's own elsewhere, so they are only claimed on a message they act on.
			return None
		return script

	def event_gainFocus(self, obj: object, nextHandler: Callable[[], None]) -> None:
		if _isTelegramObject(obj):
			_telegramModule._cleanTelegramControlName(obj)
			if _telegramModule.silencesFocus(obj):
				return
		nextHandler()

	def event_focusEntered(self, obj: object, nextHandler: Callable[[], None]) -> None:
		if _isTelegramObject(obj):
			_telegramModule._cleanTelegramControlName(obj)
			if _telegramModule.silencesFocus(obj, entered=True) or _telegramModule.omitsListName(obj):
				return
		nextHandler()

	@script(
		# Translators: The description of a command to move focus to Telegram's chat list.
		description=_("Move focus to chat list"),
		gesture="kb:alt+1",
	)
	def script_focusChatList(self, gesture: "inputCore.InputGesture") -> None:
		# NVDA resolves a user-assigned gesture from its own gesture map, which
		# ignores per-instance bindings. The foreground test therefore belongs
		# here, so a reassigned command still cannot act outside Telegram.
		if not _telegramIsInForeground():
			_passGestureToApplication(gesture)
			return
		_telegramModule.focusChatList()

	@script(
		# Translators: The description of a command to move focus to the messages of the open Telegram chat.
		description=_("Go to messages"),
		gesture="kb:alt+2",
	)
	def script_focusMessageList(self, gesture: "inputCore.InputGesture") -> None:
		if not _telegramIsInForeground():
			_passGestureToApplication(gesture)
			return
		_telegramModule.focusMessageList()

	@script(
		# Translators: The description of a command to move focus to Telegram's chat folders.
		description=_("Move focus to list of chat folders"),
		gesture="kb:alt+4",
	)
	def script_focusChatFolders(self, gesture: "inputCore.InputGesture") -> None:
		if not _telegramIsInForeground():
			_passGestureToApplication(gesture)
			return
		_telegramModule.focusChatFolders()

	@script(
		# Translators: The description of a command to move focus to the field for writing a Telegram message.
		description=_("Go to message input field"),
		gesture="kb:alt+d",
	)
	def script_focusMessageInput(self, gesture: "inputCore.InputGesture") -> None:
		if not _telegramIsInForeground():
			_passGestureToApplication(gesture)
			return
		_telegramModule.focusMessageInput()

	@script(
		# Translators: The description of a command to change the speed of the playing voice message.
		description=_("Increase/decrease the playback speed of voice messages"),
		gesture="kb:alt+s",
	)
	def script_changePlaybackSpeed(self, gesture: "inputCore.InputGesture") -> None:
		if not _telegramIsInForeground():
			_passGestureToApplication(gesture)
			return
		_telegramModule.changePlaybackSpeed()

	@script(
		# Translators: The description of a command to close Telegram's player of voice messages and music.
		description=_("Close audio player"),
		gesture="kb:alt+e",
	)
	def script_closePlayer(self, gesture: "inputCore.InputGesture") -> None:
		if not _telegramIsInForeground():
			_passGestureToApplication(gesture)
			return
		_telegramModule.closePlayer()

	@script(
		# Translators: The description of a command to open Telegram's main menu.
		description=_("Open main menu"),
		gesture="kb:alt+m",
	)
	def script_openMainMenu(self, gesture: "inputCore.InputGesture") -> None:
		if not _telegramIsInForeground():
			_passGestureToApplication(gesture)
			return
		_telegramModule.openMainMenu()

	@script(
		# Translators: The description of a command to show version information.
		description=_(
			"Open Telegram Desktop and add-on version information and the state of screen reader mode"
			" in a read-only window",
		),
		gesture="kb:NVDA+alt+v",
	)
	def script_showVersions(self, gesture: "inputCore.InputGesture") -> None:
		if not _telegramIsInForeground():
			_passGestureToApplication(gesture)
			return
		_telegramModule.showVersions(ADDON_SUMMARY, str(_codeAddon.manifest["version"]))

	@script(
		# Translators: The description of a command that lists what can be done in Telegram from outside it.
		description=_(
			"Control Telegram's notifications, connection, proxies, theme, chat folders and updates"
		),
		gesture="kb:NVDA+alt+c",
	)
	def script_showCliMenu(self, gesture: "inputCore.InputGesture") -> None:
		_runCliCommand(_cliModule.showMenu, gesture)

	@script(
		# Translators: The description of a command for the notifications of Telegram.
		description=_("Turn Telegram's notifications on or off"),
	)
	def script_toggleNotifications(self, gesture: "inputCore.InputGesture") -> None:
		_runCliCommand(_cliModule.toggleNotifications, gesture)

	@script(
		# Translators: The description of a command for the connection of Telegram.
		description=_("Report the state of Telegram's connection"),
	)
	def script_reportConnection(self, gesture: "inputCore.InputGesture") -> None:
		_runCliCommand(_cliModule.reportConnection, gesture)

	@script(
		# Translators: The description of a command for the proxy of Telegram.
		description=_("Turn Telegram's proxy on or off"),
	)
	def script_toggleProxy(self, gesture: "inputCore.InputGesture") -> None:
		_runCliCommand(_cliModule.toggleProxy, gesture)

	@script(
		# Translators: The description of a command for the proxies of Telegram.
		description=_("Switch Telegram to its next proxy"),
	)
	def script_useNextProxy(self, gesture: "inputCore.InputGesture") -> None:
		_runCliCommand(_cliModule.useNextProxy, gesture)

	@script(
		# Translators: The description of a command to hang up a Telegram call.
		description=_("Decline the incoming call, or end the call in progress"),
		gesture="kb:alt+n",
	)
	def script_endCall(self, gesture: "inputCore.InputGesture") -> None:
		if not _telegramIsInForeground():
			_passGestureToApplication(gesture)
			return
		_telegramModule.endCall()

	@script(
		# Translators: The description of a command to open the links in the focused Telegram message.
		description=_("Show links in the current message"),
		gesture="kb:control+enter",
	)
	def script_showMessageLinks(self, gesture: "inputCore.InputGesture") -> None:
		# Ctrl+Enter also sends a message from Telegram's composer, so it goes
		# back to Telegram unless focus is on a message.
		if not _telegramIsInForeground() or not _telegramModule.showMessageLinks():
			_passGestureToApplication(gesture)

	@script(
		# Translators: The description of a command that reads the message a Telegram reply answers.
		description=_("Read the original message of the current reply"),
		gesture="kb:leftArrow",
	)
	def script_reportReplyQuote(self, gesture: "inputCore.InputGesture") -> None:
		# Telegram does nothing with Left Arrow on a message. Off a message, the
		# key is NVDA's again.
		if not _telegramIsInForeground() or not _telegramModule.reportReplyQuote():
			_runNVDACommandInstead(self, gesture)

	@script(
		# Translators: The description of a command to reply to the focused Telegram message.
		description=_("Reply to message"),
		gesture="kb:enter",
	)
	def script_replyToMessage(self, gesture: "inputCore.InputGesture") -> None:
		if not _telegramIsInForeground() or not _telegramModule.replyToMessage():
			_runNVDACommandInstead(self, gesture)

	@script(
		# Translators: The description of a command to save what is in the focused Telegram message.
		description=_("Save the files or photos in the current message"),
		gesture="kb:control+s",
	)
	def script_saveMessageFile(self, gesture: "inputCore.InputGesture") -> None:
		if not _telegramIsInForeground() or not _telegramModule.saveMessageFile():
			_runNVDACommandInstead(self, gesture)

	@script(
		# Translators: The description of a command for the file of the focused Telegram message.
		description=_("Download the file in the current message, or show it in its folder"),
		gesture="kb:space",
	)
	def script_showMessageFile(self, gesture: "inputCore.InputGesture") -> None:
		if not _telegramIsInForeground() or not _telegramModule.showMessageFile():
			_runNVDACommandInstead(self, gesture)

	@script(
		# Translators: The description of a command to edit the focused Telegram message.
		description=_("Edit message"),
		gesture="kb:backspace",
	)
	def script_editMessage(self, gesture: "inputCore.InputGesture") -> None:
		if not _telegramIsInForeground() or not _telegramModule.editMessage():
			_runNVDACommandInstead(self, gesture)
