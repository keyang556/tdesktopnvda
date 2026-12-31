from __future__ import annotations

import importlib.util
from pathlib import Path
import sys
import types
import unittest


MODULE_PATH = Path(__file__).resolve().parents[1] / "addon" / "globalPlugins" / "telegramDesktop.py"

ADDON_SUMMARY = "Telegram Desktop Accessibility"


_SETTINGS = {
	"SENDER_NAMES": "senderNames",
	"SENDER_NAMES_ALL": "all",
	"SENDER_NAMES_SENT": "sent",
	"SENDER_NAMES_RECEIVED": "received",
	"SENDER_NAMES_NONE": "none",
	"SAY_YOU": "sayYou",
	"OMIT_SEEN": "omitSeen",
	"TEXT_BEFORE_MEDIA": "textBeforeMedia",
	"OMIT_CHAT_STATUS": "omitChatStatus",
	"CHAT_TYPE_POSITION": "chatTypePosition",
	"CHAT_TYPE_BEFORE_NAME": "beforeName",
	"CHAT_TYPE_AFTER_NAME": "afterName",
	"CHAT_TYPE_NOT_SAID": "none",
	"SAY_MUTED_CHATS": "sayMutedChats",
	"OMIT_LIST_NAMES": "omitListNames",
	"READ_NEW_MESSAGES": "readNewMessages",
	"PLAY_SENT_SOUND": "playSentSound",
}
# The commands that act anywhere in Telegram, with their default gestures.
_PLAIN_COMMANDS = {
	"focusMessageList": "kb:alt+2",
	"focusChatFolders": "kb:alt+4",
	"focusMessageInput": "kb:alt+d",
	"changePlaybackSpeed": "kb:alt+s",
	"closePlayer": "kb:alt+e",
}
# The commands that go through Telegram's command line interface, with its function for each.
_CLI_COMMANDS = {
	"showCliMenu": "showMenu",
	"toggleNotifications": "toggleNotifications",
	"reportConnection": "reportConnection",
	"toggleProxy": "toggleProxy",
	"useNextProxy": "useNextProxy",
}
_CHECK_BOX_SETTINGS = (
	"sayYou",
	"omitSeen",
	"textBeforeMedia",
	"omitChatStatus",
	"sayMutedChats",
	"readNewMessages",
	"playSentSound",
	"omitListNames",
)


class _FakeGlobalPlugin:
	def getScript(self, gesture):
		return self._fallbackScript

	def terminate(self):
		pass


class _FakeConfig(dict):
	"""NVDA's configuration, holding the sections its spec describes."""

	def __init__(self):
		super().__init__()
		self.spec = {}

	def __missing__(self, section):
		self[section] = {}
		return self[section]


class _FakeChoice:
	def __init__(self, parent, choices):
		self.choices = choices
		self.selection = -1

	def SetSelection(self, selection):
		self.selection = selection

	def GetSelection(self):
		return self.selection


class _FakeCheckBox:
	def __init__(self, parent, label):
		self.label = label
		self.value = None

	def SetValue(self, value):
		self.value = value

	def GetValue(self):
		return self.value


class _FakeSizerHelper:
	def __init__(self, parent, sizer):
		self.items = []

	def addLabeledControl(self, label, controlClass, **kwargs):
		control = controlClass(None, **kwargs)
		self.items.append((label, control))
		return control

	def addItem(self, item):
		self.items.append((item.label, item))
		return item


class _FakeObject:
	def __init__(
		self,
		appName="telegram",
		productName="Telegram Desktop",
		appPath=r"C:\Program Files\Telegram Desktop\Telegram.exe",
	):
		self.appModule = types.SimpleNamespace(
			appName=appName,
			productName=productName,
			appPath=appPath,
			processID=42,
		)
		self.name = ""


class _FakeGesture:
	"""A keyboard gesture that records whether NVDA passed it to the application."""

	def __init__(self):
		self.sent = 0

	def send(self):
		self.sent += 1


class _UnsendableGesture:
	"""A gesture source such as braille, which cannot be sent to the application."""

	def send(self):
		raise NotImplementedError


def _loadGlobalPluginModule():
	telegramModule = types.ModuleType("qualifiedTelegramAppModule")
	telegramModule.calls = []
	telegramModule.focusChatList = lambda: telegramModule.calls.append("focus")
	telegramModule.openMainMenu = lambda: telegramModule.calls.append("menu")
	telegramModule.endCall = lambda: telegramModule.calls.append("end")
	telegramModule.version = "7.6.0.0"
	telegramModule._telegramVersion = lambda: telegramModule.version
	# Returns whether focus was on a message; otherwise Ctrl+Enter goes back to Telegram.
	telegramModule.focusIsOnMessage = True
	telegramModule.showMessageLinks = lambda: (
		telegramModule.calls.append("links"),
		telegramModule.focusIsOnMessage,
	)[1]
	telegramModule._cleanTelegramControlName = lambda obj: setattr(obj, "name", "cleaned")
	telegramModule.CONFIG_SECTION = "telegramDesktop"
	telegramModule.REPLY_READING = "replyReading"
	telegramModule.REPLY_READING_TELEGRAM = "telegram"
	telegramModule.REPLY_READING_UNIGRAM = "unigram"
	telegramModule.REPLY_READING_LINE_MR = "lineMR"
	for name, value in _SETTINGS.items():
		setattr(telegramModule, name, value)
	telegramModule.CONFIG_SPEC = {"replyReading": "the spec"}
	for name in _PLAIN_COMMANDS:
		setattr(telegramModule, name, lambda name=name: telegramModule.calls.append(name))
	telegramModule.showVersions = lambda name, version: telegramModule.calls.append((name, version))
	telegramModule.watching = None
	telegramModule.watchMessages = lambda isInForeground: setattr(telegramModule, "watching", isInForeground)
	telegramModule.stopWatchingMessages = lambda: setattr(telegramModule, "watching", None)
	telegramModule.silenced = False
	telegramModule.silencesFocus = lambda obj, entered=False: telegramModule.silenced
	telegramModule.listNameOmitted = False
	telegramModule.omitsListName = lambda obj: telegramModule.listNameOmitted
	telegramModule.editApplies = True
	telegramModule.canEditMessage = lambda: telegramModule.replyQuoteApplies and telegramModule.editApplies
	telegramModule.replyToMessage = lambda: telegramModule.replyQuoteApplies
	telegramModule.editMessage = lambda: telegramModule.canEditMessage()
	for name in ("SaveMessageFile", "ShowMessageFile"):
		setattr(telegramModule, f"can{name}", lambda: telegramModule.replyQuoteApplies)
		setattr(telegramModule, name[0].lower() + name[1:], lambda: telegramModule.replyQuoteApplies)
	# Whether focus is on a message, so Left Arrow, Enter and Backspace are the add-on's.
	telegramModule.replyQuoteApplies = True
	telegramModule.isOnMessage = lambda: telegramModule.replyQuoteApplies
	telegramModule.reportReplyQuote = lambda: (
		telegramModule.calls.append("quote"),
		telegramModule.replyQuoteApplies,
	)[1]

	cliModule = types.ModuleType("qualifiedTelegramCli")
	cliModule.calls = []
	cliModule.stop = lambda: cliModule.calls.append("stop")
	cliModule.Telegram = lambda path, processID, version: (path, processID, version)
	cliModule.isSupported = lambda version: version.startswith("7.6")
	for name in _CLI_COMMANDS.values():
		setattr(cliModule, name, lambda telegram, name=name: cliModule.calls.append((name, telegram)))

	codeAddon = types.SimpleNamespace(
		loadModule={
			"appModules.telegram": telegramModule,
			"globalPlugins._telegramCli": cliModule,
		}.__getitem__,
		manifest={"summary": ADDON_SUMMARY, "version": "0.1.5"},
	)
	addonHandler = types.ModuleType("addonHandler")
	addonHandler.initTranslation = lambda: None
	addonHandler.getCodeAddon = lambda: codeAddon

	api = types.ModuleType("api")
	api.foregroundObject = None
	api.getForegroundObject = lambda: api.foregroundObject

	globalPluginHandler = types.ModuleType("globalPluginHandler")
	globalPluginHandler.GlobalPlugin = _FakeGlobalPlugin

	globalVars = types.ModuleType("globalVars")
	globalVars.appArgs = types.SimpleNamespace(secure=False)

	ui = types.ModuleType("ui")
	ui.messages = []
	ui.message = ui.messages.append

	logHandler = types.ModuleType("logHandler")
	logHandler.log = types.SimpleNamespace(debugWarning=lambda *args, **kwargs: None)

	def fakeScript(*, description, gesture=None, gestures=None, **kwargs):
		"""Mirror the parts of NVDA's script decorator this add-on relies on."""
		collected = list(gestures or [])
		if gesture is not None:
			collected.append(gesture)

		def decorator(function):
			function.__doc__ = description
			function.gestures = collected
			return function

		return decorator

	scriptHandler = types.ModuleType("scriptHandler")
	scriptHandler.script = fakeScript
	# The objects NVDA's script lookup asks in turn, each with the command it
	# would answer with; this plug-in is one of them.
	scriptHandler.lookupOrder = []
	scriptHandler.getGlobalMapScripts = lambda gesture: []
	scriptHandler._yieldObjectsForFindScript = lambda gesture: (
		(obj, None) for obj in scriptHandler.lookupOrder
	)
	scriptHandler._getObjScript = lambda obj, gesture, globalMapScripts: getattr(obj, "command", None)

	importlibStub = types.ModuleType("importlib")
	importlibStub.reload = lambda module: module

	config = types.ModuleType("config")
	config.conf = _FakeConfig()

	gui = types.ModuleType("gui")
	guiHelper = types.ModuleType("gui.guiHelper")
	guiHelper.BoxSizerHelper = _FakeSizerHelper
	settingsDialogs = types.ModuleType("gui.settingsDialogs")
	settingsDialogs.SettingsPanel = object
	settingsDialogs.NVDASettingsDialog = types.SimpleNamespace(categoryClasses=[])
	gui.guiHelper = guiHelper
	gui.settingsDialogs = settingsDialogs

	wx = types.ModuleType("wx")
	wx.Choice = _FakeChoice
	wx.BoxSizer = object
	wx.CheckBox = _FakeCheckBox

	stubs = {
		"addonHandler": addonHandler,
		"api": api,
		"config": config,
		"globalPluginHandler": globalPluginHandler,
		"globalVars": globalVars,
		"gui": gui,
		"gui.guiHelper": guiHelper,
		"gui.settingsDialogs": settingsDialogs,
		"importlib": importlibStub,
		"logHandler": logHandler,
		"scriptHandler": scriptHandler,
		"ui": ui,
		"wx": wx,
	}
	previous = {name: sys.modules.get(name) for name in stubs}
	sys.modules.update(stubs)
	try:
		spec = importlib.util.spec_from_file_location("telegram_global_plugin_under_test", MODULE_PATH)
		module = importlib.util.module_from_spec(spec)
		module._ = lambda message: message
		assert spec.loader is not None
		spec.loader.exec_module(module)
		module._testApi = api
		module._testScriptHandler = scriptHandler
		module._testConfig = config
		module._testSettingsDialog = settingsDialogs.NVDASettingsDialog
		module._testTelegramModule = telegramModule
		module._testCliModule = cliModule
		module._testGlobalVars = globalVars
		module._testUi = ui
		return module
	finally:
		for name, value in previous.items():
			if value is None:
				sys.modules.pop(name, None)
			else:
				sys.modules[name] = value


class TelegramGlobalPluginTests(unittest.TestCase):
	def setUp(self):
		self.module = _loadGlobalPluginModule()
		self.module._testApi.foregroundObject = _FakeObject()

	def test_default_gestures_are_declared_so_nvda_can_reassign_them(self):
		self.assertEqual(self.module.GlobalPlugin.script_focusChatList.gestures, ["kb:alt+1"])
		self.assertEqual(self.module.GlobalPlugin.script_openMainMenu.gestures, ["kb:alt+m"])
		self.assertEqual(self.module.GlobalPlugin.script_endCall.gestures, ["kb:alt+n"])
		self.assertEqual(self.module.GlobalPlugin.script_showCliMenu.gestures, ["kb:NVDA+alt+c"])

	def test_leaves_the_call_shortcuts_of_telegram_to_telegram(self):
		for name in ("answerCall", "toggleCallMicrophone", "toggleCallCamera"):
			self.assertFalse(hasattr(self.module.GlobalPlugin, f"script_{name}"))

	def test_recognises_telegram_on_linux(self):
		for appName, appPath, expected in (
			("telegram", "/usr/bin/Telegram", True),
			("telegram-desktop", "/usr/bin/telegram-desktop", True),
			("firefox", "/usr/bin/firefox", False),
			("telegram-desktop", r"C:\Other\telegram-desktop.exe", False),
			("telegram", "", False),
		):
			with self.subTest(appName=appName, appPath=appPath):
				obj = _FakeObject(appName, appName, appPath)
				self.assertIs(self.module._isTelegramObject(obj), expected)

	def test_every_default_gesture_is_used_once(self):
		gestures = [
			gesture
			for name in dir(self.module.GlobalPlugin)
			if name.startswith("script_")
			for gesture in getattr(self.module.GlobalPlugin, name).gestures
		]

		self.assertCountEqual(gestures, set(gestures))

	def test_commands_are_grouped_under_this_addon_in_the_gesture_editor(self):
		self.assertEqual(self.module.GlobalPlugin.scriptCategory, ADDON_SUMMARY)

	def test_commands_are_described_for_the_gesture_editor(self):
		descriptions = [
			getattr(self.module.GlobalPlugin, name).__doc__
			for name in dir(self.module.GlobalPlugin)
			if name.startswith("script_")
		]

		self.assertEqual(
			self.module.GlobalPlugin.script_focusChatList.__doc__,
			"Move focus to chat list",
		)
		self.assertEqual(self.module.GlobalPlugin.script_openMainMenu.__doc__, "Open main menu")
		self.assertEqual(
			self.module.GlobalPlugin.script_endCall.__doc__,
			"Decline the incoming call, or end the call in progress",
		)
		self.assertTrue(all(descriptions))

	def test_message_links_command_is_bound_to_control_enter(self):
		self.assertEqual(self.module.GlobalPlugin.script_showMessageLinks.gestures, ["kb:control+enter"])
		self.assertEqual(
			self.module.GlobalPlugin.script_showMessageLinks.__doc__,
			"Show links in the current message",
		)

	def test_control_enter_on_a_message_is_handled_here(self):
		gesture = _FakeGesture()

		self.module.GlobalPlugin().script_showMessageLinks(gesture)

		self.assertEqual(self.module._testTelegramModule.calls, ["links"])
		self.assertEqual(gesture.sent, 0)

	def test_control_enter_elsewhere_in_telegram_still_reaches_telegram(self):
		self.module._testTelegramModule.focusIsOnMessage = False
		gesture = _FakeGesture()

		self.module.GlobalPlugin().script_showMessageLinks(gesture)

		self.assertEqual(self.module._testTelegramModule.calls, ["links"])
		self.assertEqual(gesture.sent, 1)

	def test_control_enter_outside_telegram_is_not_touched(self):
		self.module._testApi.foregroundObject = _FakeObject("notepad")
		gesture = _FakeGesture()

		self.module.GlobalPlugin().script_showMessageLinks(gesture)

		self.assertEqual(self.module._testTelegramModule.calls, [])
		self.assertEqual(gesture.sent, 1)

	def test_reply_quote_command_is_bound_to_left_arrow(self):
		self.assertEqual(self.module.GlobalPlugin.script_reportReplyQuote.gestures, ["kb:leftArrow"])
		self.assertEqual(
			self.module.GlobalPlugin.script_reportReplyQuote.__doc__,
			"Read the original message of the current reply",
		)

	def test_left_arrow_on_a_message_reads_the_quote(self):
		gesture = _FakeGesture()

		self.module.GlobalPlugin().script_reportReplyQuote(gesture)

		self.assertEqual(self.module._testTelegramModule.calls, ["quote"])
		self.assertEqual(gesture.sent, 0)

	def test_left_arrow_is_claimed_only_on_a_message(self):
		plugin = self.module.GlobalPlugin()
		plugin._fallbackScript = plugin.script_reportReplyQuote

		self.assertEqual(plugin.getScript(_FakeGesture()), plugin.script_reportReplyQuote)

		# In the composer, NVDA has to keep reading what Left Arrow moves over.
		self.module._testTelegramModule.replyQuoteApplies = False
		self.assertIsNone(plugin.getScript(_FakeGesture()))

	def test_reassigned_left_arrow_still_reaches_telegram_off_a_message(self):
		self.module._testTelegramModule.replyQuoteApplies = False
		gesture = _FakeGesture()

		self.module.GlobalPlugin().script_reportReplyQuote(gesture)

		self.assertEqual(gesture.sent, 1)

	def test_reassigned_left_arrow_off_a_message_runs_nvdas_own_command(self):
		# A gesture assigned in the Input Gestures dialog skips getScript. In the
		# composer, NVDA's caret command has to run so the character is read.
		self.module._testTelegramModule.replyQuoteApplies = False
		plugin = self.module.GlobalPlugin()
		plugin.command = plugin.script_reportReplyQuote
		ran = []
		composer = types.SimpleNamespace(command=ran.append)
		self.module._testScriptHandler.lookupOrder = [plugin, types.SimpleNamespace(), composer]
		gesture = _FakeGesture()

		plugin.script_reportReplyQuote(gesture)

		self.assertEqual(ran, [gesture])
		self.assertEqual(gesture.sent, 0)

	def test_reassigned_left_arrow_outside_telegram_runs_nvdas_own_command(self):
		self.module._testApi.foregroundObject = _FakeObject("notepad")
		ran = []
		self.module._testScriptHandler.lookupOrder = [types.SimpleNamespace(command=ran.append)]
		gesture = _FakeGesture()

		self.module.GlobalPlugin().script_reportReplyQuote(gesture)

		self.assertEqual(ran, [gesture])
		self.assertEqual(self.module._testTelegramModule.calls, [])

	def test_left_arrow_is_sent_on_when_nvdas_lookup_fails(self):
		self.module._testTelegramModule.replyQuoteApplies = False
		self.module._testScriptHandler._yieldObjectsForFindScript = lambda gesture: 1 / 0
		gesture = _FakeGesture()

		self.module.GlobalPlugin().script_reportReplyQuote(gesture)

		self.assertEqual(gesture.sent, 1)

	def test_reply_setting_is_registered_with_nvda(self):
		self.assertEqual(
			self.module._testConfig.conf.spec["telegramDesktop"],
			{"replyReading": "the spec"},
		)

	def test_settings_panel_is_offered_while_the_plugin_runs(self):
		categories = self.module._testSettingsDialog.categoryClasses
		plugin = self.module.GlobalPlugin()

		self.assertIn(self.module.TelegramSettingsPanel, categories)
		plugin.terminate()
		self.assertNotIn(self.module.TelegramSettingsPanel, categories)

	def test_new_messages_are_watched_while_the_plugin_runs(self):
		telegram = self.module._telegramModule
		plugin = self.module.GlobalPlugin()
		self.assertIs(telegram.watching, self.module._telegramIsInForeground)
		plugin.terminate()
		self.assertIsNone(telegram.watching)

	def test_commands_on_their_way_end_with_the_plugin(self):
		self.module.GlobalPlugin().terminate()
		self.assertEqual(self.module._testCliModule.calls, ["stop"])

	def _fillSettings(self):
		section = self.module._testConfig.conf["telegramDesktop"]
		section.update(replyReading="unigram", senderNames="all", chatTypePosition="beforeName")
		section.update({setting: index % 2 == 0 for index, setting in enumerate(_CHECK_BOX_SETTINGS)})
		return section

	def test_settings_panel_shows_and_saves_every_choice(self):
		section = self._fillSettings()
		for setting, values in (
			("replyReading", ("telegram", "unigram", "lineMR")),
			("senderNames", ("all", "sent", "received", "none")),
			("chatTypePosition", ("beforeName", "afterName", "none")),
		):
			for before, value in enumerate(values):
				with self.subTest(setting=setting, value=value):
					section[setting] = value
					others = {key: other for key, other in section.items() if key != setting}
					panel = self.module.TelegramSettingsPanel()

					panel.makeSettings(None)
					choice = panel._choices[setting][0]
					self.assertEqual(len(choice.choices), len(values))
					self.assertEqual(choice.GetSelection(), before)
					after = (before + 1) % len(values)
					choice.SetSelection(after)
					panel.onSave()

					self.assertEqual(section, {**others, setting: values[after]})
		self.assertEqual(self.module.TelegramSettingsPanel.title, ADDON_SUMMARY)

	def test_settings_panel_shows_and_saves_every_check_box(self):
		section = self._fillSettings()
		shown = {setting: section[setting] for setting in _CHECK_BOX_SETTINGS}
		panel = self.module.TelegramSettingsPanel()

		panel.makeSettings(None)
		boxes = panel._checkBoxes
		self.assertEqual({setting: box.GetValue() for setting, box in boxes.items()}, shown)
		for box in boxes.values():
			box.SetValue(not box.GetValue())
		panel.onSave()

		for setting, value in shown.items():
			self.assertEqual(section[setting], not value)

	def test_navigation_and_player_commands(self):
		plugin = self.module.GlobalPlugin()
		calls = self.module._testTelegramModule.calls
		for name, key in _PLAIN_COMMANDS.items():
			with self.subTest(name=name):
				command = getattr(plugin, f"script_{name}")
				self.assertEqual(command.gestures, [key])
				self.module._testApi.foregroundObject = _FakeObject()
				inside, outside = _FakeGesture(), _FakeGesture()
				command(inside)
				self.assertEqual((calls.pop(), inside.sent), (name, 0))
				self.module._testApi.foregroundObject = _FakeObject("notepad")
				command(outside)
				self.assertEqual((calls, outside.sent), ([], 1))

	def test_version_information_is_shown_only_in_telegram(self):
		plugin = self.module.GlobalPlugin()
		calls = self.module._testTelegramModule.calls
		self.assertEqual(plugin.script_showVersions.gestures, ["kb:NVDA+alt+v"])
		inside, outside = _FakeGesture(), _FakeGesture()
		plugin.script_showVersions(inside)
		self.assertEqual((calls.pop(), inside.sent), ((ADDON_SUMMARY, "0.1.5"), 0))
		self.module._testApi.foregroundObject = _FakeObject("notepad")
		plugin.script_showVersions(outside)
		self.assertEqual((calls, outside.sent), ([], 1))

	def test_the_keys_for_a_message_are_claimed_only_on_one(self):
		plugin = self.module.GlobalPlugin()
		module = self.module._testTelegramModule
		for command, key in (
			(plugin.script_replyToMessage, "kb:enter"),
			(plugin.script_editMessage, "kb:backspace"),
			(plugin.script_saveMessageFile, "kb:control+s"),
			(plugin.script_showMessageFile, "kb:space"),
		):
			with self.subTest(key=key):
				self.assertEqual(command.gestures, [key])
				plugin._fallbackScript = command
				for applies, claimed in ((True, command), (False, None)):
					module.replyQuoteApplies = applies
					self.assertEqual(plugin.getScript(_FakeGesture()), claimed)
					gesture = _FakeGesture()
					command(gesture)
					self.assertEqual(gesture.sent, int(not applies))

	def test_backspace_is_left_to_telegram_while_messages_are_selected(self):
		plugin = self.module.GlobalPlugin()
		plugin._fallbackScript = plugin.script_editMessage
		self.module._testTelegramModule.editApplies = False

		self.assertIsNone(plugin.getScript(_FakeGesture()))

	def test_focus_moved_by_a_command_is_not_announced(self):
		plugin = self.module.GlobalPlugin()
		announced = []
		self.module._testTelegramModule.silenced = True

		plugin.event_gainFocus(_FakeObject(), lambda: announced.append("gain"))
		plugin.event_focusEntered(_FakeObject(), lambda: announced.append("entered"))
		self.assertEqual(announced, [])

		plugin.event_gainFocus(_FakeObject("notepad"), lambda: announced.append("notepad"))
		self.assertEqual(announced, ["notepad"])

	def test_an_omitted_list_name_silences_only_entering_the_list(self):
		plugin = self.module.GlobalPlugin()
		announced = []
		self.module._testTelegramModule.listNameOmitted = True

		plugin.event_focusEntered(_FakeObject(), lambda: announced.append("entered"))
		plugin.event_gainFocus(_FakeObject(), lambda: announced.append("gain"))

		self.assertEqual(announced, ["gain"])

	def test_commands_forward_to_this_addons_qualified_app_module(self):
		plugin = self.module.GlobalPlugin()

		plugin.script_focusChatList(_FakeGesture())
		plugin.script_openMainMenu(_FakeGesture())
		plugin.script_endCall(_FakeGesture())

		self.assertEqual(
			self.module._testTelegramModule.calls,
			["focus", "menu", "end"],
		)

	def test_cli_commands_go_to_the_telegram_in_front(self):
		plugin = self.module.GlobalPlugin()
		telegram = (r"C:\Program Files\Telegram Desktop\Telegram.exe", 42, "7.6.0.0")
		for name, function in _CLI_COMMANDS.items():
			with self.subTest(name=name):
				getattr(plugin, f"script_{name}")(_FakeGesture())
				self.assertEqual(self.module._testCliModule.calls.pop(), (function, telegram))

	def test_cli_commands_pass_through_outside_telegram(self):
		self.module._testApi.foregroundObject = _FakeObject("notepad")
		plugin = self.module.GlobalPlugin()
		for name in _CLI_COMMANDS:
			gesture = _FakeGesture()
			getattr(plugin, f"script_{name}")(gesture)
			self.assertEqual(gesture.sent, 1)
		self.assertEqual(self.module._testCliModule.calls, [])

	def test_cli_commands_never_start_an_earlier_telegram(self):
		plugin = self.module.GlobalPlugin()
		for version in ("7.5.4.0", ""):
			self.module._testTelegramModule.version = version
			plugin.script_showCliMenu(_FakeGesture())
		self.assertEqual(self.module._testCliModule.calls, [])
		self.assertEqual(self.module._testUi.messages, ["This needs Telegram Desktop 7.6 or later"] * 2)

	def test_cli_commands_do_nothing_in_secure_mode(self):
		self.module._testGlobalVars.appArgs.secure = True
		self.module.GlobalPlugin().script_showCliMenu(_FakeGesture())
		self.assertEqual(self.module._testCliModule.calls, [])

	def test_commands_pass_through_outside_telegram(self):
		self.module._testApi.foregroundObject = _FakeObject("notepad")
		plugin = self.module.GlobalPlugin()
		gestures = [_FakeGesture() for _index in range(3)]

		plugin.script_focusChatList(gestures[0])
		plugin.script_openMainMenu(gestures[1])
		plugin.script_endCall(gestures[2])

		self.assertEqual(self.module._testTelegramModule.calls, [])
		self.assertEqual([gesture.sent for gesture in gestures], [1] * len(gestures))

	def test_unigram_is_not_treated_as_telegram_desktop_and_shortcuts_pass_through(self):
		self.module._testApi.foregroundObject = _FakeObject(
			productName="38833FF26BA1D.UnigramPreview",
			appPath=r"C:\Program Files\WindowsApps\38833FF26BA1D.UnigramPreview\Unigram.exe",
		)
		plugin = self.module.GlobalPlugin()
		gestures = [_FakeGesture() for _index in range(3)]

		plugin.script_focusChatList(gestures[0])
		plugin.script_openMainMenu(gestures[1])
		plugin.script_endCall(gestures[2])

		self.assertFalse(self.module._telegramIsInForeground())
		self.assertEqual(self.module._testTelegramModule.calls, [])
		self.assertEqual([gesture.sent for gesture in gestures], [1] * len(gestures))

	def test_unknown_telegram_app_name_collision_fails_closed(self):
		obj = _FakeObject(
			productName="Some Other Application",
			appPath=r"C:\OtherApp\telegram.exe",
		)

		self.assertFalse(self.module._isTelegramObject(obj))

	def test_missing_telegram_metadata_fails_closed(self):
		obj = _FakeObject(productName="", appPath="")

		self.assertFalse(self.module._isTelegramObject(obj))

	def test_gesture_reaches_the_application_outside_telegram(self):
		self.module._testApi.foregroundObject = _FakeObject("notepad")
		gesture = _FakeGesture()

		self.module.GlobalPlugin().script_focusChatList(gesture)

		self.assertEqual(gesture.sent, 1)

	def test_gesture_is_kept_from_the_application_inside_telegram(self):
		gesture = _FakeGesture()

		self.module.GlobalPlugin().script_focusChatList(gesture)

		self.assertEqual(gesture.sent, 0)

	def test_plugin_does_not_claim_its_default_gestures_in_unigram(self):
		self.module._testApi.foregroundObject = _FakeObject(
			productName="38833FF26BA1D.UnigramPreview",
			appPath=r"C:\Program Files\WindowsApps\38833FF26BA1D.UnigramPreview\Telegram.exe",
		)
		plugin = self.module.GlobalPlugin()
		plugin._fallbackScript = object()

		self.assertIsNone(plugin.getScript(_FakeGesture()))

	def test_plugin_claims_its_default_gestures_in_telegram_desktop(self):
		plugin = self.module.GlobalPlugin()
		plugin._fallbackScript = object()

		self.assertIs(plugin.getScript(_FakeGesture()), plugin._fallbackScript)

	def test_unsendable_gesture_does_not_break_the_command(self):
		self.module._testApi.foregroundObject = _FakeObject("notepad")

		self.module.GlobalPlugin().script_openMainMenu(_UnsendableGesture())

		self.assertEqual(self.module._testTelegramModule.calls, [])

	def test_unreadable_foreground_fails_closed(self):
		plugin = self.module.GlobalPlugin()
		self.module._testApi.getForegroundObject = lambda: (_ for _ in ()).throw(RuntimeError())
		gesture = _FakeGesture()

		plugin.script_focusChatList(gesture)

		self.assertEqual(self.module._testTelegramModule.calls, [])
		self.assertEqual(gesture.sent, 1)

	def test_telegram_name_is_cleaned_before_focus_continues(self):
		obj = _FakeObject()
		observedNames = []

		self.module.GlobalPlugin().event_gainFocus(obj, lambda: observedNames.append(obj.name))

		self.assertEqual(observedNames, ["cleaned"])

	def test_non_telegram_object_is_never_renamed(self):
		obj = _FakeObject("notepad")

		self.module.GlobalPlugin().event_focusEntered(obj, lambda: None)

		self.assertEqual(obj.name, "")

	def test_unigram_object_is_never_renamed(self):
		obj = _FakeObject(
			productName="38833FF26BA1D.UnigramPreview",
			appPath=r"C:\Program Files\WindowsApps\38833FF26BA1D.UnigramPreview\Unigram.exe",
		)

		self.module.GlobalPlugin().event_focusEntered(obj, lambda: None)

		self.assertEqual(obj.name, "")


if __name__ == "__main__":
	unittest.main()
