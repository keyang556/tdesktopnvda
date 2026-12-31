"""The app module as Linda, the port of NVDA to Linux, loads it: without UI Automation."""

from __future__ import annotations

import importlib
import os
from pathlib import Path
import sys
import tempfile
import types
import unittest


ADDON_PATH = Path(__file__).resolve().parents[1] / "addon"
_VK_MENU = 0x12


class _Node:
	"""Behave like one of Linda's NVDA objects for an AT-SPI accessible."""

	def __init__(
		self,
		role,
		name="",
		*children,
		states=(),
		interfaces=(),
		at=(0, 0),
		width=40,
		identifier="",
		description="",
	):
		self.atspiRole = role
		self.atspiName = self.name = name
		self.atspiStates = frozenset({"showing", "focusable", *states})
		self.atspiInterfaces = frozenset(interfaces)
		self.accessibleId = identifier or "QApplication.Ui::RpWidget"
		self.description = description
		self.location = types.SimpleNamespace(left=at[0], top=at[1], width=width)
		self.processID = 1
		self.windowHandle = 0
		self.appModule = types.SimpleNamespace(appName="telegram", productVersion="")
		self.parent = None
		self.children = list(children)
		for child in children:
			child.parent = self
		self.focusRequests = 0
		self.actions = []

	@property
	def childCount(self):
		return len(self.children)

	def setFocus(self):
		self.focusRequests += 1

	def doAction(self, index):
		self.actions.append(index)

	def getChild(self, index):
		return self.children[index]

	def hide(self):
		self.atspiStates -= {"showing"}
		return self


def _loadModule():
	def module(name, **attributes):
		stub = types.ModuleType(name)
		stub.__dict__.update(attributes)
		return stub

	state = types.SimpleNamespace(focus=None, foreground=None, windows=[], keysDown=set(), sent=[], calls=[])
	messages: list[str] = []
	silent = types.SimpleNamespace(debug=lambda *a, **k: None, debugWarning=lambda *a, **k: None)
	appModules = module("appModules")
	appModules.__path__ = [str(ADDON_PATH / "appModules")]
	stubs = {
		"addonHandler": module(
			"addonHandler",
			getCodeAddon=lambda: types.SimpleNamespace(
				getTranslationsInstance=lambda: types.SimpleNamespace(gettext=lambda text: text),
			),
		),
		"api": module(
			"api",
			getFocusObject=lambda: state.focus,
			getForegroundObject=lambda: state.foreground,
			getDesktopObject=lambda: types.SimpleNamespace(children=state.windows),
		),
		"appModuleHandler": module("appModuleHandler", AppModule=object),
		"appModules": appModules,
		"config": module("config", conf={}),
		"controlTypes": module(
			"controlTypes",
			Role=types.SimpleNamespace,
			State=types.SimpleNamespace,
		),
		"core": module(
			"core",
			callLater=lambda delay, function, *args: state.calls.append((function, args)),
		),
		"keyboardHandler": module(
			"keyboardHandler",
			KeyboardInputGesture=types.SimpleNamespace(
				fromName=lambda name: types.SimpleNamespace(send=lambda: state.sent.append(name)),
			),
		),
		"linuxPlatform": module("linuxPlatform"),
		"linuxPlatform.files": module("linuxPlatform.files", startfile=lambda url: state.sent.append(url)),
		"logHandler": module("logHandler", log=silent),
		"nvdaBuiltin": module("nvdaBuiltin"),
		"nvdaBuiltin.appModules": module("nvdaBuiltin.appModules"),
		"nvdaBuiltin.appModules.telegram": module(
			"nvdaBuiltin.appModules.telegram",
			AppModule=type("LindaAppModule", (), {}),
		),
		"ui": module("ui", message=messages.append),
		"winUser": module(
			"winUser",
			VK_SHIFT=0x10,
			VK_CONTROL=0x11,
			VK_MENU=_VK_MENU,
			VK_LWIN=0x5B,
			VK_RWIN=0x5C,
			getKeyState=lambda key: 0x8000 if key in state.keysDown else 0,
		),
		# Linda has neither of these.
		"comInterfaces": None,
		"UIAHandler": None,
	}
	own = ("appModules.telegram", "appModules._telegramAtSpi")
	previous = {name: sys.modules.get(name) for name in (*stubs, *own)}
	sys.modules.update(stubs)
	try:
		controlTypes = sys.modules["controlTypes"]
		controlTypes.Role = _enum("LIST LISTITEM BUTTON MENUITEM POPUPMENU MENU")
		controlTypes.State = _enum("SELECTED HASPOPUP")
		telegram = importlib.import_module("appModules.telegram")
	finally:
		for name, value in previous.items():
			if value is None:
				sys.modules.pop(name, None)
			else:
				sys.modules[name] = value
	return telegram, state, messages


def _enum(names):
	from enum import Enum

	return Enum("Values", names)


def _button(name, *children, **kwargs):
	return _Node("button", name, *children, **kwargs)


class _MainWindow:
	"""Telegram 7.2.10's main window, as its tree is on Linux."""

	def __init__(self):
		self.folder = _Node("list item", "All chats", states={"selected"})
		self.folders = _Node("list", "Folders", self.folder, interfaces={"Selection"})
		self.sideMenu = _Node("push button menu", "Main menu")
		self.dialogsMenu = _Node("push button menu", "Main menu").hide()
		self.search = _Node("text", "Search", states={"editable"})
		self.chat = _Node("list item", "Alice, Hello", states={"selected"})
		self.chats = _Node("list", "Chats", self.chat, _Node("list item", "Bob"))
		self.message = _Node("list item", "Hello https://example.com/a")
		self.messageList = _Node("list", "Messages", self.message, states={"multiselectable"})
		self.composer = _Node("text", "Write a message...", states={"editable"})
		self.speed = _button("Playback speed: 1.5x", at=(700, 50))
		self.playPause = _button("Pause", at=(300, 50))
		self.close = _button("Close player", at=(760, 50))
		self.player = _Node(
			"filler",
			"",
			self.playPause,
			_Node("filler", "", _Node("filler", "", _button("Volume", at=(680, 50)), self.speed)),
			self.close,
		)
		history = _Node(
			"filler",
			"",
			_button("Cancel").hide(),
			_Node("filler", "", self.messageList),
			_Node("text", "Write a message...", self.composer),
		)
		dialogs = _Node(
			"filler",
			"",
			_Node("filler", "", self.dialogsMenu, _Node("text", "Search", self.search)),
			_Node("filler", "", _Node("filler", "", self.chats)),
		)
		self.window = _Node(
			"frame",
			"(3) Alice \u2013 (12)",
			_Node("filler", "", self.sideMenu, _Node("filler", "", self.folders)),
			_Node("filler", "", history, self.player, dialogs),
		)


class TelegramLinuxTests(unittest.TestCase):
	def setUp(self):
		self.module, self.state, self.messages = _loadModule()
		self.main = _MainWindow()
		self.state.foreground = self.main.window
		self.state.windows = [self.main.window]

	def runCalls(self, limit=500):
		for _step in range(limit):
			if not self.state.calls:
				return
			function, args = self.state.calls.pop(0)
			function(*args)
		self.fail("the calls never end")

	def press(self, button):
		"""Give a button the focus a command asked for."""
		self.assertEqual(button.focusRequests, 1)
		button.atspiStates |= {"focused"}
		self.runCalls()

	def test_extends_lindas_own_app_module(self):
		self.assertEqual(self.module.AppModule.__mro__[1].__name__, "LindaAppModule")

	def test_focuses_the_lists_and_the_message_field(self):
		for command, target in (
			(self.module.focusChatList, self.main.chats),
			(self.module.focusMessageList, self.main.messageList),
			(self.module.focusChatFolders, self.main.folders),
			(self.module.focusMessageInput, self.main.composer),
		):
			with self.subTest(target=target.name):
				command()
				self.assertEqual(target.focusRequests, 1)
		self.assertEqual(self.messages, [])

	def test_repeats_the_chat_that_already_has_the_focus(self):
		self.state.focus = self.main.chat
		self.module.focusChatList()
		self.assertEqual(self.messages, ["Alice, Hello"])
		self.assertEqual(self.main.chats.focusRequests, 0)

	def test_does_not_take_the_search_field_for_the_message_field(self):
		self.main.composer.hide()
		self.main.composer.parent.hide()
		self.module.focusMessageInput()
		self.assertEqual(self.main.search.focusRequests, 0)
		self.assertEqual(self.messages, ["Message input field not found"])

	def test_reports_controls_telegram_does_not_make_focusable(self):
		self.main.chats.atspiStates -= {"focusable"}
		self.module.focusChatList()
		self.assertEqual(self.messages, ["Chat list not found"])

	def test_presses_the_visible_menu_button_once_the_shortcut_is_released(self):
		self.state.keysDown = {_VK_MENU}
		self.module.openMainMenu()
		self.assertEqual(self.main.dialogsMenu.focusRequests, 0)
		self.assertEqual(self.main.sideMenu.focusRequests, 1)
		self.main.sideMenu.atspiStates |= {"focused"}
		self.assertTrue(self.module.silencesFocus(self.main.sideMenu))
		for _step in range(3):
			function, args = self.state.calls.pop(0)
			function(*args)
		# Alt+Space would open the window's own menu.
		self.assertEqual(self.state.sent, [])
		self.state.keysDown = set()
		self.runCalls()
		self.assertEqual(self.state.sent, ["space"])
		self.assertFalse(self.module.silencesFocus(self.main.sideMenu))

	def test_sends_no_key_when_the_button_never_gets_the_focus(self):
		self.module.openMainMenu()
		self.runCalls()
		self.assertEqual(self.state.sent, [])
		self.assertEqual(self.messages, ["Main menu is not available"])

	def test_sends_no_key_when_the_user_leaves_the_window(self):
		self.module.openMainMenu()
		self.main.sideMenu.atspiStates |= {"focused"}
		self.state.foreground = _Node("frame", "Terminal")
		self.runCalls()
		self.assertEqual(self.state.sent, [])

	def test_changes_the_speed_and_puts_the_focus_back(self):
		self.state.focus = self.main.message
		self.module.changePlaybackSpeed()
		self.press(self.main.speed)
		self.assertEqual(self.state.sent, ["space"])
		self.assertEqual(self.messages, ["Playback speed: 1.5x"])
		self.assertEqual(self.main.message.focusRequests, 1)

	def test_puts_the_focus_back_only_after_telegram_took_the_key(self):
		self.state.focus = self.main.message
		self.module.changePlaybackSpeed()
		self.main.speed.atspiStates |= {"focused"}
		while not self.state.sent:
			function, args = self.state.calls.pop(0)
			function(*args)
		self.assertEqual((self.main.message.focusRequests, self.messages), (0, []))
		self.main.speed.atspiName = "Playback speed: 2x"
		self.runCalls()
		self.assertEqual((self.main.message.focusRequests, self.messages), (1, ["Playback speed: 2x"]))

	def test_leaves_the_focus_where_the_user_moves_it_after_a_player_command(self):
		self.state.focus = self.main.message
		for window in (self.main.window, _Node("frame", "Other")):
			with self.subTest(window=window.name):
				self.messages.clear()
				self.state.sent.clear()
				self.state.foreground = self.main.window
				self.module.changePlaybackSpeed()
				self.main.speed.atspiStates |= {"focused"}
				while not self.state.sent:
					function, args = self.state.calls.pop(0)
					function(*args)
				if window is self.main.window:
					self.main.speed.atspiStates -= {"focused"}
				self.state.foreground = window
				self.runCalls()
				self.assertEqual(self.main.message.focusRequests, 0)
				self.assertEqual(self.messages, ["Playback speed: 1.5x"])
				self.assertFalse(self.module.silencesFocus(self.main.message))

	def test_puts_the_focus_back_when_the_player_is_gone(self):
		self.state.focus = self.main.message
		self.module.closePlayer()
		self.main.close.atspiStates |= {"focused"}
		while not self.state.sent:
			function, args = self.state.calls.pop(0)
			function(*args)
		self.main.close.hide().atspiStates -= {"focused"}
		self.runCalls()
		self.assertEqual(self.main.message.focusRequests, 1)
		self.assertEqual(self.messages, ["The audio player has been closed"])

	def test_a_repeated_player_command_takes_over_from_the_first(self):
		self.state.focus = self.main.message
		self.module.changePlaybackSpeed()
		self.main.speed.atspiStates |= {"focused"}
		while not self.state.sent:
			function, args = self.state.calls.pop(0)
			function(*args)
		self.state.focus = self.main.speed
		self.module.changePlaybackSpeed()
		self.runCalls()
		self.assertEqual(self.state.sent, ["space", "space"])
		self.assertEqual(self.main.message.focusRequests, 1)
		self.assertEqual(self.messages, ["Playback speed: 1.5x"])
		self.assertFalse(self.module.silencesFocus(self.main.playPause))

	def test_closes_the_player_even_without_a_speed_to_change(self):
		self.main.speed.hide()
		self.module.changePlaybackSpeed()
		self.assertEqual(self.messages, ["Nothing is playing right now"])
		self.module.closePlayer()
		self.press(self.main.close)
		self.assertEqual(self.state.sent, ["space"])
		self.assertEqual(self.main.playPause.focusRequests, 0)

	def test_reports_that_nothing_plays_when_the_player_is_hidden(self):
		self.main.player.hide()
		for control in (self.main.playPause, self.main.speed, self.main.close):
			control.hide()
		self.module.closePlayer()
		self.assertEqual(self.messages, ["Nothing is playing right now"])

	def test_tells_messages_from_chats(self):
		self.state.focus = self.main.message
		self.assertTrue(self.module.isOnMessage())
		self.assertTrue(self.module.canEditMessage())
		self.main.message.atspiStates |= {"selected"}
		self.assertFalse(self.module.canEditMessage())
		self.state.focus = self.main.chat
		self.assertFalse(self.module.isOnMessage())
		self.state.focus = self.main.folder
		self.assertFalse(self.module.isOnMessage())

	def test_opens_the_link_of_a_message(self):
		self.state.focus = self.main.message
		self.assertTrue(self.module.showMessageLinks())
		self.assertEqual(self.state.sent, ["https://example.com/a"])

	def test_replies_through_the_context_menu(self):
		reply = _Node("menu item", "Reply")
		popup = _Node("popup menu", "", _Node("filler", "", _Node("menu item", "Copy Text"), reply))
		self.state.focus = self.main.message
		self.assertTrue(self.module.replyToMessage())
		self.assertEqual(self.state.sent, ["applications"])
		self.state.focus = popup.children[0].children[0]
		self.runCalls()
		self.assertEqual(reply.actions, [0])
		self.assertEqual(self.messages, [])

	def _messages(self, *names):
		rows = [_Node("list item", name) for name in names]
		for row in rows:
			row.parent = self.main.messageList
		return rows

	def _look(self):
		"""Let the add-on look at the open chat once."""
		function, args = self.state.calls.pop(0)
		function(*args)
		self.assertEqual(len(self.state.calls), 1)

	def _watch(self, *names):
		self.main.messageList.children = self._messages(*names)
		self.inForeground = True
		self.module.watchMessages(lambda: self.inForeground)
		self._look()
		self.assertEqual(self.messages, [])

	def test_reads_new_messages_from_others_once(self):
		rows = self.main.messageList.children
		self._watch("Bob\nOne\nReceived at 10:00")
		rows = self.main.messageList.children
		rows += self._messages(
			"Not seen\nMe\nTwo\nSent at 10:01",
			"Bob\nThree\nReceived at 10:02",
			"Alice joined the group",
		)
		self._look()
		self._look()
		self.assertEqual(self.messages, ["Bob\nThree\nReceived at 10:02", "Alice joined the group"])

	def test_reads_the_same_text_again(self):
		self._watch("Bob\nHi\nReceived at 9:00", "Bob\nOk\nReceived at 10:00")
		self.main.messageList.children += self._messages("Bob\nOk\nReceived at 10:00")
		self._look()
		self.assertEqual(self.messages, ["Bob\nOk\nReceived at 10:00"])

	def test_reads_a_new_message_below_the_unread_mark(self):
		self._watch("Seen\nMe\nOne", "Not seen\nMe\nTwo")
		one, two = self.main.messageList.children
		two.atspiName = two.name = "Seen\nMe\nTwo"
		bar = _Node("separator", "Unread messages")
		self.main.messageList.children = [one, two, bar, *self._messages("Bob\nThree")]
		self._look()
		self.assertEqual(self.messages, ["Bob\nThree"])

	def test_does_not_read_messages_loaded_from_history(self):
		self._watch("Bob\nTen", "Bob\nEleven")
		messageList = self.main.messageList
		messageList.children = self._messages("Bob\nEight", "Bob\nNine") + messageList.children
		self._look()
		messageList.children += self._messages(*(f"Bob\n{number}" for number in range(12, 62)))
		self._look()
		del messageList.children[-1]
		self._look()
		self.assertEqual(self.messages, [])

	def test_does_not_read_a_chat_that_is_opened(self):
		self._watch("Bob\nOne")
		old = self.main.messageList
		new = _Node("list", "Messages", states={"multiselectable"})
		new.children = self._messages("Carol\nHello", "Carol\nThere")
		new.parent = old.parent
		old.parent.children = [new]
		old.hide()
		for _step in range(3):
			self._look()
		self.assertEqual(self.messages, [])
		new.children += self._messages("Carol\nNow")
		self._look()
		self.assertEqual(self.messages, ["Carol\nNow"])

	def test_reads_nothing_that_came_while_telegram_was_behind(self):
		self._watch("Bob\nOne")
		self.inForeground = False
		self._look()
		self.main.messageList.children += self._messages("Bob\nTwo")
		self._look()
		self.inForeground = True
		self._look()
		self.assertEqual(self.messages, [])

	def test_can_be_told_not_to_read_new_messages(self):
		self.module._SETTING_DEFAULTS["readNewMessages"] = False
		self._watch("Bob\nOne")
		self.main.messageList.children += self._messages("Bob\nTwo")
		self._look()
		self.assertEqual(self.messages, [])

	def test_sounds_a_message_once_it_is_sent(self):
		self.module._playSentSound = lambda: self.messages.append("sound")
		self.module._learnedSentTexts.add("Sent")
		self._watch("Bob\nOne")
		for text, delivery in (("Two", "Sent"), ("Three", "Sending")):
			row = self._messages(f"Not seen\nMe\n{text}\n{delivery} at 10:00")[0]
			row.children = [
				_Node("table cell", "Not seen", identifier="seen"),
				_Node("table cell", text, identifier="message"),
				_Node("table cell", delivery, identifier="delivery"),
			]
			self.main.messageList.children += [row]
			self._look()
			self.assertEqual(self.messages, ["sound"])
		row.children[2].name = row.children[2].atspiName = "Sent"
		self._look()
		self._look()
		self.assertEqual(self.messages, ["sound", "sound"])

	def test_sounds_a_message_in_saved_messages(self):
		self.module._playSentSound = lambda: self.messages.append("sound")
		self.main.window.name = "Opgeslagen berichten \u2013 (12)"
		self.main.chats.children[1] = _Node(
			"list item",
			"Opgeslagen berichten, Ann, One",
			_Node("table cell", "Opgeslagen berichten", identifier="type"),
			_Node("table cell", "Ann", identifier="name"),
		)
		self._watch("Ann\nOne\nReceived at 10:00")
		row = self._messages("Ann\nTwo\nReceived at 10:01")[0]
		row.children = [_Node("table cell", "Ann", identifier="sender")]
		self.main.messageList.children += [row]
		self._look()
		self.assertEqual(self.messages, ["sound"])

	def test_stops_looking_for_new_messages(self):
		self._watch("Bob\nOne")
		self.module.stopWatchingMessages()
		self.runCalls(limit=2)

	def _fileMessage(self, *commands, fileName="a.pdf"):
		"""Focus a file, whose menu has these commands, in a Telegram that takes the keys sent to it."""
		focus = self.state.focus = self.main.message
		focus.children = [
			_Node("table cell", "Ready", identifier="download"),
			_Node("table cell", fileName, identifier="filename"),
		]
		self.items = []

		def send(name):
			self.state.sent.append(name)
			if name == "applications":
				isSelected = "selected" in focus.atspiStates
				names = ("Delete Selected", "Download Selected") if isSelected else ("Reply", *commands)
				self.items = [_Node("menu item", item) for item in names]
				_Node("popup menu", "", *self.items)
				self.state.focus = self.items[0]
			elif name == "escape":
				self.state.focus = focus
			elif name == "control+space":
				focus.atspiStates ^= {"selected"}

		self.module.KeyboardInputGesture.fromName = lambda name: types.SimpleNamespace(
			send=lambda: send(name)
		)

	def _pressed(self):
		return [item.name for item in self.items if item.actions]

	def test_saves_the_file_of_a_message(self):
		self._fileMessage()
		self.state.keysDown = {_VK_MENU}
		self.assertTrue(self.module.saveMessageFile())
		self.assertEqual(self.state.sent, [])
		self.state.keysDown = set()
		self.runCalls()
		self.assertEqual(self.state.sent, ["control+space", "applications"])
		self.assertEqual(self._pressed(), ["Download Selected"])
		self.assertEqual(self.messages, ["Downloading"])

	def test_space_passes_through_in_classic_or_unidentified_views(self):
		for identifier in ("QApplication.HistoryInner", "QApplication.Ui::RpWidget", ""):
			with self.subTest(identifier=identifier):
				self.main.messageList.accessibleId = identifier
				self._fileMessage()
				self.assertFalse(self.module.showMessageFile())
				self.assertTrue(self.module.canSaveMessageFile())
				self.runCalls()
				self.assertEqual(self.state.sent, [])

	def test_shows_the_file_of_a_message(self):
		self.main.messageList.accessibleId = "QApplication.HistoryView::ListWidget"
		self._fileMessage("Save As...", "Show in Folder")
		self.assertTrue(self.module.showMessageFile())
		self.runCalls()
		self.assertEqual(self._pressed(), ["Show in Folder"])
		self.state.sent.clear()
		self._fileMessage("Save As...")
		self.module._lastFileKey = (None, None, 0.0)
		self.assertTrue(self.module.showMessageFile())
		self.runCalls()
		self.assertEqual(self.state.sent, ["applications", "escape"])
		self.assertEqual(self._pressed(), [])
		self.assertEqual(self.messages, ["Telegram cannot show this file. Press Control+S to download it"])

	def test_leaves_the_keys_alone_without_a_file(self):
		self.main.messageList.accessibleId = "QApplication.HistoryView::ListWidget"
		self._fileMessage(fileName="song.mp3")
		self.assertFalse(self.module.showMessageFile())
		self.state.focus = self.main.chat
		self.assertFalse(self.module.saveMessageFile())
		self.assertFalse(self.module.showMessageFile())

	@unittest.skipUnless(os.path.isdir("/proc/self/fd"), "needs Linux")
	def test_reads_the_version_from_the_open_log(self):
		self.main.window.processID = os.getpid()
		self.assertEqual(self.module._telegramVersion(), "")
		with tempfile.TemporaryDirectory() as folder, open(Path(folder, "log.txt"), "w+b") as telegramLog:
			telegramLog.write(b"[2026.12.24 01:00:00] Launched version: 7002010, install beta: [FALSE]\n")
			telegramLog.flush()
			self.assertEqual(self.module._telegramVersion(), "7.2.10")

	def test_has_no_version_without_the_process(self):
		self.main.window.processID = 0
		self.assertEqual(self.module._telegramVersion(), "")

	def test_reads_the_cells_of_a_message(self):
		name = "Alice\nIn reply to Bob: Meet at 10:30?\nSounds good"
		cells = (
			("sender", "Alice"),
			("reply", "In reply to Bob: Meet at 10:30?"),
			("message", "Sounds good"),
		)
		message = _Node(
			"list item", name, *(_Node("table cell", text, identifier=key) for key, text in cells)
		)
		_Node("list", "Messages", message, states={"multiselectable"})
		self.state.focus = message
		self.module.reportReplyQuote()
		self.assertEqual(self.messages, ["Bob: Meet at 10:30?"])
		self.assertEqual(
			self.module._readReply(self.module._rowCells(message), name),
			"Alice\nIn reply to Bob\nSounds good",
		)

	def _oldMessage(self, name, *labels):
		"""Focus a message as Telegram before 7.5.4 gives it, with only the labels of its cells."""
		row = _Node("list item", name, *(_Node("table cell", label) for label in labels))
		_Node("list", "Messages", row, states={"multiselectable"})
		self.state.focus = row
		return self.module._spokenRowName(row, name)

	def test_reads_replies_of_earlier_versions(self):
		spoken = self._oldMessage(
			"Seen\nMe\nIn reply to Bob: Meet at 10:30?\nSounds good\nSent at 10:31",
			*("Seen", "Sender", "Reply", "Message", "Delivery", "Time"),
		)
		self.assertEqual(spoken, "You\nIn reply to Bob\nSounds good\nSent at 10:31")
		self.module.reportReplyQuote()
		self.assertEqual(self.messages, ["Bob: Meet at 10:30?"])

	def test_leaves_replies_of_several_lines_as_they_are(self):
		name = "Bob\nIn reply to Me: One\nTwo\nThree\nReceived at 10:31"
		self.assertEqual(self._oldMessage(name, "Sender", "Reply", "Message", "Delivery", "Time"), name)
		self.module.reportReplyQuote()
		self.assertEqual(self.messages, ["Me: One"])

	def test_leaves_other_messages_of_earlier_versions_as_they_are(self):
		for name, labels in (
			("Bob\nReply\nReceived at 10:31", ("Sender", "Message", "Delivery", "Time")),
			("Alice joined\nthe\ngroup", ("Message",)),
			("", ("Sender", "Reply", "Message", "Delivery", "Time")),
		):
			with self.subTest(name=name):
				self.assertEqual(self._oldMessage(name, *labels), name)
				self.assertNotIn("reply", self.module._rowCells(self.state.focus))

	def test_ignores_cells_without_identifiers(self):
		self.main.message.children = [_Node("table cell", "Text")]
		self.assertEqual(self.module._rowCells(self.main.message), {})

	def test_reads_the_state_of_screen_reader_mode(self):
		self.assertTrue(self.module.screenReaderModeActive())
		self.main.sideMenu.atspiStates -= {"focusable"}
		self.assertFalse(self.module.screenReaderModeActive())
		self.state.foreground = _Node("frame", "")
		self.assertFalse(self.module.screenReaderModeActive())
		self.state.windows = [self.state.foreground]
		self.assertIsNone(self.module.screenReaderModeActive())

	def test_names_the_controls_at_the_top_of_the_main_menu(self):
		picture = _button("", at=(24, 20), width=48)
		accounts = _button("", at=(0, 84), width=274)
		resetScale = _button("", at=(220, 0), width=54)
		settings = _button("Settings", at=(0, 300), width=274)
		menu = _Node("filler", "", accounts, resetScale, picture, _Node("filler", "", settings), width=274)
		for control, name in (
			(menu, "Main menu"),
			(picture, "Profile"),
			(accounts, "Accounts"),
			(resetScale, ""),
			(settings, "Settings"),
		):
			with self.subTest(name=name):
				self.module._cleanTelegramControlName(control)
				self.assertEqual(control.name, name)

	def test_names_the_suggestion_above_the_chats(self):
		dismiss = _button("")
		suggestion = _button("", dismiss)
		chats = self.main.chats.parent
		suggestion.parent = chats
		chats.children.insert(0, suggestion)
		for control, name in ((suggestion, "Telegram suggestion"), (dismiss, "Dismiss suggestion")):
			with self.subTest(name=name):
				self.module._cleanTelegramControlName(control)
				self.assertEqual(control.name, name)

	def test_takes_no_other_button_for_a_suggestion(self):
		inner = _button("")
		outer = _button("", inner)
		self.main.messageList.parent.children.insert(0, outer)
		outer.parent = self.main.messageList.parent
		alone = _button("")
		self.main.chats.parent.children.insert(0, alone)
		alone.parent = self.main.chats.parent
		for control in (outer, inner, alone):
			self.module._cleanTelegramControlName(control)
			self.assertEqual(control.name, "")

	def test_keeps_the_names_telegram_gives(self):
		picture = _button("Set photo", at=(24, 20), width=48)
		accounts = _button("Ann", at=(0, 84), width=274)
		_Node("filler", "", accounts, picture, width=274)
		for control in (picture, accounts, self.main.player, self.main.close):
			name = control.name
			self.module._cleanTelegramControlName(control)
			self.assertEqual(control.name, name)

	def _callWindow(self):
		row = {
			"screen": _button("Screen", at=(100, 500)),
			"camera": _button("Start video", _button("Camera", at=(190, 500)), at=(168, 500)),
			"decline": _button("Decline", at=(236, 500)),
			"answer": _button("Accept", at=(304, 500)),
			"mute": _button("Mute", _button("Output", at=(394, 500)), at=(372, 500)),
			"add": _button("Add people", at=(440, 500)),
		}
		title = _Node("filler", "", _button("Minimize", at=(20, 4)), _button("Close", at=(330, 4)))
		window = _Node("frame", "Alice", title, *row.values())
		self.state.windows.append(window)
		return window, row

	def test_declines_a_call_in_the_window_in_front(self):
		window, row = self._callWindow()
		self.state.foreground = window
		self.module.endCall()
		self.press(row["decline"])
		self.assertEqual(self.state.sent, ["space"])
		self.assertEqual(self.messages, ["Decline"])
		self.assertEqual(row["answer"].focusRequests, 0)

	def _windowManager(self, activate):
		"""Put a function in the place of the one that asks the window manager for a window."""
		functions = self.module._press.__globals__
		original = functions["_activateWindow"]
		functions["_activateWindow"] = activate
		self.addCleanup(functions.__setitem__, "_activateWindow", original)

	def test_uses_the_call_window_from_the_main_window_and_comes_back(self):
		window, row = self._callWindow()
		windows = []

		def activate(target):
			windows.append(target)
			self.state.foreground = target
			return True

		self._windowManager(activate)
		self.module.endCall()
		self.assertTrue(self.module.silencesFocus(window, entered=True))
		self.press(row["decline"])
		self.assertEqual(self.state.sent, ["space"])
		self.assertEqual([id(target) for target in windows], [id(window), id(self.main.window)])
		self.assertEqual(self.messages, ["Decline"])
		self.assertFalse(self.module.silencesFocus(self.main.message))

	def test_opens_the_main_menu_from_the_call_window(self):
		window, _row = self._callWindow()
		other = _Node("frame", "Other", _Node("push button menu", "Menu"))
		other.processID = 2
		self.state.windows.insert(0, other)
		self.state.foreground = window
		self._windowManager(lambda target: setattr(self.state, "foreground", target) or True)
		self.module.openMainMenu()
		# The menu that opens has to be announced.
		self.assertFalse(self.module.silencesFocus(self.main.folder))
		self.press(self.main.sideMenu)
		self.assertEqual(self.state.sent, ["space"])
		self.assertIs(self.state.foreground, self.main.window)
		self.assertEqual(self.messages, [])

	def test_a_second_call_command_presses_its_button_before_the_window_returns(self):
		window, row = self._callWindow()
		windows = []

		def activate(target):
			windows.append(target)
			self.state.foreground = target
			return True

		self._windowManager(activate)
		self.module.endCall()
		row["decline"].atspiStates |= {"focused"}
		while not self.state.sent:
			function, args = self.state.calls.pop(0)
			function(*args)
		row["decline"].atspiStates -= {"focused"}
		self.module.endCall()
		# The first command is due to return while the keys of the second are held.
		self.state.keysDown.add(_VK_MENU)
		for _step in range(10):
			function, args = self.state.calls.pop(0)
			function(*args)
		self.assertIs(self.state.foreground, window)
		self.state.keysDown.clear()
		row["decline"].atspiStates |= {"focused"}
		self.runCalls()
		self.assertEqual(self.state.sent, ["space", "space"])
		self.assertEqual([id(target) for target in windows], [id(window), id(self.main.window)])
		self.assertEqual(self.messages, ["Decline"])
		self.assertFalse(self.module.silencesFocus(self.main.message))

	def _xServer(self, windows, active):
		"""Stand for an X server with windows given as their class and title by number."""
		sent = []

		class Window:
			def __init__(self, number):
				self.id = number

			def get_wm_class(self):
				return windows[self.id][0]

			def get_full_property(self, name, kind):
				values = {
					"_NET_ACTIVE_WINDOW": [active],
					"_NET_CLIENT_LIST": list(windows),
					"_NET_WM_NAME": windows[self.id][1].encode() if self.id in windows else b"",
				}
				return types.SimpleNamespace(value=values[name])

			def send_event(self, request, event_mask):
				sent.append(request["window"].id)

		connection = types.SimpleNamespace(
			screen=lambda: types.SimpleNamespace(root=Window(0)),
			intern_atom=lambda name: name,
			create_resource_object=lambda kind, number: Window(number),
			flush=lambda: None,
			close=lambda: None,
		)
		event = types.ModuleType("Xlib.protocol.event")
		event.ClientMessage = lambda **fields: fields
		protocol = types.ModuleType("Xlib.protocol")
		protocol.event = event
		xlib = types.ModuleType("Xlib")
		xlib.X = types.SimpleNamespace(CurrentTime=0, SubstructureRedirectMask=1, SubstructureNotifyMask=2)
		xlib.Xatom = types.SimpleNamespace(WINDOW=33)
		xlib.display = types.SimpleNamespace(Display=lambda: connection)
		xlib.protocol = protocol
		for name, stub in (("Xlib", xlib), ("Xlib.protocol", protocol), ("Xlib.protocol.event", event)):
			previous = sys.modules.get(name)
			sys.modules[name] = stub
			if previous is None:
				self.addCleanup(sys.modules.pop, name, None)
			else:
				self.addCleanup(sys.modules.__setitem__, name, previous)
		return sent

	def test_brings_only_a_window_that_cannot_be_mistaken_to_the_front(self):
		activate = self.module._press.__globals__["_activateWindow"]
		call = _Node("frame", "Alice")
		telegram, other = ("telegram", "Telegram"), ("editor", "Editor")
		windows = {1: (telegram, "Alice"), 2: (other, "Alice"), 3: (telegram, "Alice")}
		sent = self._xServer(windows, active=1)
		self.assertTrue(activate(call))
		self.assertEqual(sent, [3])
		# A chat with the same person in a window of its own.
		windows[4] = (telegram, "Alice")
		self.assertFalse(activate(call))
		self.assertEqual(sent, [3])

	def test_stays_where_the_user_went_during_a_call_command(self):
		window, row = self._callWindow()
		windows = []

		def activate(target):
			windows.append(target)
			self.state.foreground = target
			return True

		self._windowManager(activate)
		self.module.endCall()
		row["decline"].atspiStates |= {"focused"}
		while not self.state.sent:
			function, args = self.state.calls.pop(0)
			function(*args)
		self.state.foreground = _Node("frame", "Terminal")
		self.runCalls()
		self.assertEqual(len(windows), 1)
		self.assertEqual(self.messages, ["Decline"])

	def test_asks_for_the_call_window_when_it_cannot_be_brought_to_the_front(self):
		_window, row = self._callWindow()
		row["decline"].atspiStates |= {"focused"}
		for accepts in (False, True):
			with self.subTest(accepts=accepts):
				self.messages.clear()
				self._windowManager(lambda window: accepts)
				self.module.endCall()
				self.runCalls()
				self.assertEqual(self.messages, ["Switch to the call window first"])
				self.assertEqual(self.state.sent, [])
				self.assertFalse(self.module.silencesFocus(self.main.message))

	def test_takes_no_button_of_the_main_window_for_a_call(self):
		self.module.endCall()
		self.assertEqual(self.messages, ["Not in a call"])


if __name__ == "__main__":
	unittest.main()
