from __future__ import annotations

from enum import Enum
import importlib.util
from pathlib import Path
import sys
import types
import unittest


MODULE_PATH = Path(__file__).resolve().parents[1] / "addon" / "appModules" / "telegram.py"

_BOUNDING_RECTANGLE = "boundingRectangle"
_CLASS_NAME = "className"
_AUTOMATION_ID = "automationId"
_FULL_DESCRIPTION = 30159
_CONTROL_TYPE = "controlType"
_IS_OFFSCREEN = "isOffscreen"
_IS_SELECTED = "isSelected"
_NAME = "name"
_PROCESS_ID = "processId"

_BUTTON_CONTROL = "buttonControl"
_LIST_CONTROL = "listControl"
_LIST_ITEM_CONTROL = "listItemControl"
_EDIT_CONTROL = "editControl"
_MENU_CONTROL = "menuControl"
_MENU_ITEM_CONTROL = "menuItemControl"

_TREE_SCOPE_CHILDREN = 2
_TREE_SCOPE_DESCENDANTS = 4
_TREE_SCOPE_SUBTREE = 7


class _Role(Enum):
	LIST = "list"
	LISTITEM = "listItem"
	BUTTON = "button"
	GROUPING = "grouping"
	MENUBUTTON = "menuButton"
	DROPDOWNBUTTON = "dropDownButton"
	EDITABLETEXT = "editableText"
	MENU = "menu"
	MENUITEM = "menuItem"
	POPUPMENU = "popupMenu"


class _State(Enum):
	SELECTED = "selected"
	HASPOPUP = "hasPopup"


class _FakeCondition:
	def __init__(self, predicate):
		self._predicate = predicate

	def matches(self, element):
		return self._predicate(element)


class _FakeWalker:
	def GetParentElement(self, element):
		return element.parent

	@staticmethod
	def _siblings(element):
		return element.parent.children if element.parent is not None else [element]

	def GetPreviousSiblingElement(self, element):
		siblings = self._siblings(element)
		index = siblings.index(element)
		return siblings[index - 1] if index > 0 else None

	def GetNextSiblingElement(self, element):
		siblings = self._siblings(element)
		index = siblings.index(element)
		return siblings[index + 1] if index + 1 < len(siblings) else None


class _FakeNullElement:
	"""Behave like comtypes' non-None NULL interface pointer."""

	def __bool__(self):
		return False

	def __getattr__(self, name):
		raise ValueError("NULL COM pointer access")


class _FakeClient:
	RawViewWalker = _FakeWalker()

	def CreatePropertyCondition(self, propertyId, value):
		return _FakeCondition(lambda element: element.propertyValue(propertyId) == value)

	def CreatePropertyConditionEx(self, propertyId, value, flags):
		assert flags == 2
		return _FakeCondition(lambda element: value in str(element.propertyValue(propertyId)))

	def CreateAndConditionFromArray(self, conditions):
		return _FakeCondition(lambda element: all(condition.matches(element) for condition in conditions))

	def CreateOrConditionFromArray(self, conditions):
		return _FakeCondition(lambda element: any(condition.matches(element) for condition in conditions))

	def CompareElements(self, left, right):
		return left is right

	def CreateCacheRequest(self):
		return types.SimpleNamespace(properties=[], AddProperty=lambda propertyId: None)

	def GetRootElement(self):
		return self.root


class _FakeInvokePattern:
	def __init__(self, element):
		self._element = element

	def QueryInterface(self, interface):
		return self

	def Invoke(self):
		if self._element.failAction:
			raise RuntimeError("provider action failed")
		self._element.actionCount += 1


class _FakeElementArray:
	"""Behave like the IUIAutomationElementArray a FindAll query returns."""

	def __init__(self, elements):
		self._elements = list(elements)

	@property
	def Length(self):
		return len(self._elements)

	def GetElement(self, index):
		return self._elements[index]


class _FakeUIA:
	def __init__(
		self,
		*,
		role=None,
		name="",
		providerName=None,
		description="",
		className="",
		automationId="",
		states=None,
		children=None,
		isOffscreen=False,
		rectangle=None,
		failQuery=False,
		failAction=False,
		failFocus=False,
	):
		self.role = role
		self.name = name
		self.providerName = name if providerName is None else providerName
		self.description = description
		self.UIAClassName = className
		self.UIAAutomationId = automationId
		self.states = set(states or ())
		self.children = list(children or ())
		self.parent = None
		for child in self.children:
			child.parent = self
		self.isOffscreen = isOffscreen
		self.rectangle = rectangle
		self.failQuery = failQuery
		self.failAction = failAction
		self.failFocus = failFocus
		self.focused = False
		self.actionCount = 0
		self.UIAElement = self
		self.processID = 1

	@property
	def cachedName(self):
		return self.name

	@property
	def recursiveDescendants(self):
		raise AssertionError("scripts must not expand recursiveDescendants")

	def propertyValue(self, propertyId):
		controlTypes = {
			_Role.BUTTON: _BUTTON_CONTROL,
			_Role.MENUBUTTON: _BUTTON_CONTROL,
			_Role.DROPDOWNBUTTON: _BUTTON_CONTROL,
			_Role.LIST: _LIST_CONTROL,
			_Role.LISTITEM: _LIST_ITEM_CONTROL,
			_Role.EDITABLETEXT: _EDIT_CONTROL,
			_Role.MENU: _MENU_CONTROL,
			_Role.MENUITEM: _MENU_ITEM_CONTROL,
		}
		values = {
			_BOUNDING_RECTANGLE: self.rectangle,
			_CLASS_NAME: self.UIAClassName,
			_AUTOMATION_ID: self.UIAAutomationId,
			_FULL_DESCRIPTION: self.description,
			_CONTROL_TYPE: controlTypes.get(self.role),
			_IS_OFFSCREEN: self.isOffscreen,
			_IS_SELECTED: _State.SELECTED in self.states,
			_NAME: self.providerName,
			_PROCESS_ID: self.processID,
		}
		return values.get(propertyId)

	def _descendants(self):
		for child in self.children:
			yield child
			yield from child._descendants()

	def FindFirstBuildCache(self, scope, condition, cacheRequest):
		if self.failQuery:
			raise RuntimeError("provider query failed")
		if scope == _TREE_SCOPE_CHILDREN:
			nodes = iter(self.children)
		elif scope == _TREE_SCOPE_DESCENDANTS:
			nodes = self._descendants()
		elif scope == _TREE_SCOPE_SUBTREE:
			nodes = iter((self, *self._descendants()))
		else:
			raise AssertionError(f"unexpected tree scope: {scope}")
		return next((node for node in nodes if condition.matches(node)), None)

	def FindFirst(self, scope, condition):
		if self.failQuery:
			raise RuntimeError("provider query failed")
		if scope == _TREE_SCOPE_CHILDREN:
			nodes = iter(self.children)
		elif scope == _TREE_SCOPE_DESCENDANTS:
			nodes = self._descendants()
		elif scope == _TREE_SCOPE_SUBTREE:
			nodes = iter((self, *self._descendants()))
		else:
			raise AssertionError(f"unexpected tree scope: {scope}")
		return next((node for node in nodes if condition.matches(node)), None)

	def FindAll(self, scope, condition):
		if self.failQuery:
			raise RuntimeError("provider query failed")
		if scope == _TREE_SCOPE_CHILDREN:
			nodes = iter(self.children)
		elif scope == _TREE_SCOPE_DESCENDANTS:
			nodes = self._descendants()
		elif scope == _TREE_SCOPE_SUBTREE:
			nodes = iter((self, *self._descendants()))
		else:
			raise AssertionError(f"unexpected tree scope: {scope}")
		return _FakeElementArray([node for node in nodes if condition.matches(node)])

	def BuildUpdatedCache(self, cacheRequest):
		if self.failQuery:
			raise RuntimeError("provider query failed")
		assert cacheRequest.TreeScope == _TREE_SCOPE_CHILDREN
		return self

	def GetCachedChildren(self):
		# UIA gives a NULL array, not an empty one, when there are no children.
		return _FakeElementArray(self.children) if self.children else _FakeNullElement()

	def GetCachedPropertyValue(self, propertyId):
		return self.propertyValue(propertyId)

	def GetCurrentPropertyValue(self, propertyId):
		return self.propertyValue(propertyId)

	def GetCurrentPattern(self, patternId):
		return _FakeInvokePattern(self)

	def SetFocus(self):
		if self.failFocus:
			raise RuntimeError("provider focus failed")
		self.focused = True


def _loadTelegramModule(*, injectTranslation=True):
	addonHandler = types.ModuleType("addonHandler")
	addonHandler.initTranslation = lambda: None
	translations = types.SimpleNamespace(gettext=lambda message: f"translated:{message}")
	addonHandler.getCodeAddon = lambda: types.SimpleNamespace(
		getTranslationsInstance=lambda: translations,
	)

	api = types.ModuleType("api")
	api.focusObject = None
	api.foregroundObject = None
	api.getFocusObject = lambda: api.focusObject
	api.getForegroundObject = lambda: api.foregroundObject
	api.desktopObject = types.SimpleNamespace(children=[])
	api.getDesktopObject = lambda: api.desktopObject

	appModuleHandler = types.ModuleType("appModuleHandler")
	appModuleHandler.AppModule = object

	core = types.ModuleType("core")
	core.calls = []
	core.callLater = lambda delay, function, *args: core.calls.append((function, args))

	keyboardHandler = types.ModuleType("keyboardHandler")
	keyboardHandler.sent = []
	keyboardHandler.KeyboardInputGesture = types.SimpleNamespace(
		fromName=lambda name: types.SimpleNamespace(send=lambda: keyboardHandler.sent.append(name)),
	)

	winUser = types.ModuleType("winUser")
	for number, key in enumerate(("SHIFT", "CONTROL", "MENU", "LWIN", "RWIN")):
		setattr(winUser, f"VK_{key}", number)
	winUser.title = ""
	winUser.getWindowText = lambda handle: winUser.title
	winUser.foregroundProcessID = 1
	winUser.getForegroundWindow = lambda: 1
	winUser.getWindowThreadProcessID = lambda handle: (winUser.foregroundProcessID, 1)

	controlTypes = types.ModuleType("controlTypes")
	controlTypes.Role = _Role
	controlTypes.State = _State

	logHandler = types.ModuleType("logHandler")
	logHandler.log = types.SimpleNamespace(
		debug=lambda *args, **kwargs: None,
		debugWarning=lambda *args, **kwargs: None,
	)

	nvdaObjects = types.ModuleType("NVDAObjects")
	uiaModule = types.ModuleType("NVDAObjects.UIA")
	uiaModule.UIA = _FakeUIA

	ui = types.ModuleType("ui")
	ui.messages = []
	ui.message = ui.messages.append

	uiaHandler = types.ModuleType("UIAHandler")
	uiaHandler.UIA_BoundingRectanglePropertyId = _BOUNDING_RECTANGLE
	uiaHandler.UIA_ClassNamePropertyId = _CLASS_NAME
	uiaHandler.UIA_AutomationIdPropertyId = _AUTOMATION_ID
	uiaHandler.UIA_FullDescriptionPropertyId = _FULL_DESCRIPTION
	uiaHandler.UIA_ControlTypePropertyId = _CONTROL_TYPE
	uiaHandler.UIA_IsOffscreenPropertyId = _IS_OFFSCREEN
	uiaHandler.UIA_SelectionItemIsSelectedPropertyId = _IS_SELECTED
	uiaHandler.UIA_NamePropertyId = _NAME
	uiaHandler.UIA_ButtonControlTypeId = _BUTTON_CONTROL
	uiaHandler.UIA_ListControlTypeId = _LIST_CONTROL
	uiaHandler.UIA_ListItemControlTypeId = _LIST_ITEM_CONTROL
	uiaHandler.UIA_EditControlTypeId = _EDIT_CONTROL
	uiaHandler.UIA_MenuControlTypeId = _MENU_CONTROL
	uiaHandler.UIA_MenuItemControlTypeId = _MENU_ITEM_CONTROL
	uiaHandler.UIA_ProcessIdPropertyId = _PROCESS_ID
	uiaHandler.AutomationElementMode_None = 0
	uiaHandler.UIA_InvokePatternId = "invokePattern"
	uiaHandler.IUIAutomationInvokePattern = object
	uiaHandler.PropertyConditionFlags_MatchSubstring = 2
	uiaHandler.TreeScope_Children = _TREE_SCOPE_CHILDREN
	uiaHandler.TreeScope_Descendants = _TREE_SCOPE_DESCENDANTS
	uiaHandler.TreeScope_Subtree = _TREE_SCOPE_SUBTREE
	uiaHandler.handler = types.SimpleNamespace(
		clientObject=_FakeClient(),
		baseCacheRequest=object(),
	)

	config = types.ModuleType("config")
	config.conf = {}

	comInterfaces = types.ModuleType("comInterfaces")
	uiaClient = types.ModuleType("comInterfaces.UIAutomationClient")
	uiaClient.IUIAutomationInvokePattern = object
	uiaClient.tagPOINT = lambda x, y: types.SimpleNamespace(x=x, y=y)

	stubs = {
		"addonHandler": addonHandler,
		"api": api,
		"appModuleHandler": appModuleHandler,
		"comInterfaces": comInterfaces,
		"comInterfaces.UIAutomationClient": uiaClient,
		"config": config,
		"controlTypes": controlTypes,
		"core": core,
		"keyboardHandler": keyboardHandler,
		"logHandler": logHandler,
		"NVDAObjects": nvdaObjects,
		"NVDAObjects.UIA": uiaModule,
		"ui": ui,
		"UIAHandler": uiaHandler,
		"winUser": winUser,
	}
	previous = {name: sys.modules.get(name) for name in stubs}
	sys.modules.update(stubs)
	try:
		spec = importlib.util.spec_from_file_location("telegram_app_module_under_test", MODULE_PATH)
		module = importlib.util.module_from_spec(spec)
		if injectTranslation:
			module._ = lambda message: message
		assert spec.loader is not None
		spec.loader.exec_module(module)
		module._testApi = api
		module._testConfig = config
		module._testUi = ui
		module._testCore = core
		module._testKeyboard = keyboardHandler
		module._testWinUser = winUser
		module._testClient = uiaHandler.handler.clientObject
		return module
	finally:
		for name, value in previous.items():
			if value is None:
				sys.modules.pop(name, None)
			else:
				sys.modules[name] = value


_CALL_BUTTON_WIDTH = 68
_CALL_BUTTON_TOP = 480


def _callButton(name, left, *, offscreen=False, children=()):
	return _FakeUIA(
		role=_Role.BUTTON,
		name=name,
		className="class Ui::CallButton",
		automationId="class Calls::Panel.class Ui::CallButton",
		rectangle=(float(left), float(_CALL_BUTTON_TOP), float(_CALL_BUTTON_WIDTH), 68.0),
		isOffscreen=offscreen,
		children=list(children),
	)


def _callPanel(*, incoming):
	"""Build Telegram's call panel button row as calls_panel.cpp lays it out.

	The row reads Screencast - Camera - Cancel/Decline - Answer/Hangup/Redial -
	Mute - Add people, every button is a ``Ui::CallButton``, and only the camera
	and the microphone carry a device-selection corner button.
	"""
	width = _CALL_BUTTON_WIDTH
	cancelLeft = 300
	cameraLeft = cancelLeft - width
	# Telegram keeps the shared answer button beside the decline button while a
	# call rings, and slides it over the hidden one once the call is running.
	answerLeft = cancelLeft + (width if incoming else 0)
	microphoneLeft = answerLeft + width
	cameraDevice = _callButton("Camera", cameraLeft + 40)
	audioDevice = _callButton("Speaker", microphoneLeft + 40)
	panel = types.SimpleNamespace(
		screencast=_callButton("Screen sharing", cameraLeft - width, offscreen=incoming),
		camera=_callButton("Start video", cameraLeft, children=[cameraDevice]),
		decline=_callButton("Decline", cancelLeft, offscreen=not incoming),
		cancel=_callButton("Cancel", cancelLeft, offscreen=True),
		answer=_callButton("Accept" if incoming else "End call", answerLeft),
		microphone=_callButton("Mute", microphoneLeft, children=[audioDevice]),
		addPeople=_callButton("Add people", microphoneLeft + width),
		cameraDevice=cameraDevice,
		audioDevice=audioDevice,
	)
	panel.window = _FakeUIA(
		className="class Calls::Panel",
		children=[
			panel.answer,
			panel.decline,
			panel.cancel,
			panel.screencast,
			panel.camera,
			panel.microphone,
			panel.addPeople,
		],
	)
	return panel


class TelegramAppModuleTests(unittest.TestCase):
	def setUp(self):
		self.module = _loadTelegramModule()

	def test_unregistered_fallback_module_loads_its_addon_translation(self):
		module = _loadTelegramModule(injectTranslation=False)

		self.assertEqual(module._MAIN_MENU_CLASS_NAMES["Window::MainMenu"], "translated:Main menu")

	def test_profile_label_is_applied_before_focus_announcement(self):
		obj = _FakeUIA(
			automationId="class Window::MainMenu.class Ui::UserpicButton",
			className="class Ui::UserpicButton",
			role=_Role.BUTTON,
		)
		observedNames = []

		self.module.AppModule().event_gainFocus(obj, lambda: observedNames.append(obj.name))

		self.assertEqual(observedNames, ["Profile"])

	def test_accounts_label_is_applied_before_focus_announcement(self):
		obj = _FakeUIA(
			automationId="class Window::MainMenu.class Window::MainMenu::ToggleAccountsButton",
			className="class Window::MainMenu::ToggleAccountsButton",
			role=_Role.BUTTON,
		)

		self.module.AppModule().event_gainFocus(obj, lambda: None)

		self.assertEqual(obj.name, "Accounts")

	def test_only_the_main_menu_container_itself_is_named(self):
		menu = _FakeUIA(
			automationId="class MainWindow.class Ui::LayerStackWidget.class Window::MainMenu",
			className="class Window::MainMenu",
			role=_Role.GROUPING,
		)
		ancestor = _FakeUIA(
			automationId="class MainWindow.class Window::MainMenu.class Ui::ScrollArea",
			className="class Ui::ScrollArea",
			role=_Role.GROUPING,
		)

		appModule = self.module.AppModule()
		appModule.event_focusEntered(menu, lambda: None)
		appModule.event_focusEntered(ancestor, lambda: None)

		self.assertEqual(menu.name, "Main menu")
		self.assertEqual(ancestor.name, "")

	def test_existing_provider_name_is_preserved(self):
		obj = _FakeUIA(
			automationId="class Window::MainMenu.class Ui::UserpicButton",
			className="class Ui::UserpicButton",
			role=_Role.BUTTON,
			name="",
			providerName="Telegram profile",
		)

		self.module._cleanTelegramControlName(obj)

		self.assertEqual(obj.name, "Telegram profile")

	def test_composer_buttons_use_provider_name_or_translated_fallback(self):
		stickers = _FakeUIA(
			automationId="ButtonStickers",
			role=_Role.BUTTON,
			providerName="Emoji and stickers",
		)
		voice = _FakeUIA(automationId="btnVoiceMessage", role=_Role.BUTTON)

		self.module._cleanTelegramControlName(stickers)
		self.module._cleanTelegramControlName(voice)

		self.assertEqual(stickers.name, "Emoji and stickers")
		self.assertEqual(voice.name, "Record voice message")

	def test_suggestion_uses_unique_descendant_text(self):
		obj = _FakeUIA(
			automationId="class MainWindow.class Dialogs::TopBarSuggestionContent",
			className="class Dialogs::TopBarSuggestionContent",
			children=[
				_FakeUIA(name="Your Premium expires soon"),
				_FakeUIA(name="Your Premium expires soon"),
				_FakeUIA(name="Renew now"),
			],
		)

		self.module._cleanTelegramControlName(obj)

		self.assertEqual(obj.name, "Your Premium expires soon, Renew now")

	def test_suggestion_and_dismiss_button_have_safe_fallbacks(self):
		suggestion = _FakeUIA(
			automationId="class MainWindow.class Dialogs::TopBarSuggestionContent",
			className="class Dialogs::TopBarSuggestionContent",
		)
		dismiss = _FakeUIA(
			automationId=("class MainWindow.class Dialogs::TopBarSuggestionContent.class Ui::IconButton"),
			className="class Ui::IconButton",
		)

		self.module._cleanTelegramControlName(suggestion)
		self.module._cleanTelegramControlName(dismiss)

		self.assertEqual(suggestion.name, "Telegram suggestion")
		self.assertEqual(dismiss.name, "Dismiss suggestion")

	def test_class_chain_provider_name_does_not_block_known_label(self):
		chain = "class Window::MainMenu.class Ui::UserpicButton"
		obj = _FakeUIA(
			automationId=chain,
			className="class Ui::UserpicButton",
			name=chain,
			providerName=chain,
		)

		self.module._cleanTelegramControlName(obj)

		self.assertEqual(obj.name, "Profile")

	def test_unknown_control_stops_announcing_rtti_chain(self):
		chain = "class MainWindow.class Ui::RpWidget.class Ui::IconButton"
		obj = _FakeUIA(automationId=chain, className="class Ui::IconButton", name=chain)

		self.module._cleanTelegramControlName(obj)

		self.assertEqual(obj.name, "")

	def test_rtti_chain_detection_does_not_consume_ordinary_names(self):
		self.assertTrue(self.module._isRttiClassChain("class MainWindow.struct Dialogs::Widget"))
		self.assertFalse(self.module._isRttiClassChain(""))
		self.assertFalse(self.module._isRttiClassChain("class of 99"))
		self.assertFalse(self.module._isRttiClassChain("holiday.photo.jpg"))

	def test_chat_list_is_detected_by_msvc_rtti_class_name(self):
		chatList = _FakeUIA(role=_Role.LIST, name="聊天", className="class Dialogs::InnerWidget")

		self.assertTrue(self.module.isTelegramChatList(chatList))

	def test_chat_list_detection_does_not_depend_on_accessible_name(self):
		chatList = _FakeUIA(role=_Role.LIST, name="Chats", className="class Settings::InnerWidget")

		self.assertFalse(self.module.isTelegramChatList(chatList))

	def test_chat_list_detection_requires_list_role(self):
		obj = _FakeUIA(role=_Role.BUTTON, className="class Dialogs::InnerWidget")

		self.assertFalse(self.module.isTelegramChatList(obj))

	def test_alt_1_focuses_selected_chat_and_preserves_telegram_name(self):
		first = _FakeUIA(role=_Role.LISTITEM, name="Alice")
		selected = _FakeUIA(role=_Role.LISTITEM, name="已儲存的訊息", states={_State.SELECTED})
		chatList = _FakeUIA(
			role=_Role.LIST,
			name="聊天",
			className="class Dialogs::InnerWidget",
			children=[first, selected],
		)
		self.module._testApi.foregroundObject = _FakeUIA(children=[chatList])

		self.module.focusChatList()

		self.assertFalse(first.focused)
		self.assertTrue(selected.focused)
		self.assertEqual(selected.name, "已儲存的訊息")

	def test_alt_1_falls_back_to_first_chat(self):
		first = _FakeUIA(role=_Role.LISTITEM, name="Alice")
		chatList = _FakeUIA(
			role=_Role.LIST,
			className="Dialogs::InnerWidget",
			children=[first],
		)
		self.module._testApi.foregroundObject = chatList

		self.module.focusChatList()

		self.assertTrue(first.focused)

	def test_alt_1_repeats_current_telegram_chat_name(self):
		current = _FakeUIA(role=_Role.LISTITEM, name="Saved Messages")
		chatList = _FakeUIA(
			role=_Role.LIST,
			className="class Dialogs::InnerWidget",
			children=[current],
		)
		self.module._testApi.foregroundObject = chatList
		self.module._testApi.focusObject = current

		self.module.focusChatList()

		self.assertEqual(self.module._testUi.messages, ["Saved Messages"])

	def test_alt_1_reports_empty_chat_list(self):
		self.module._testApi.foregroundObject = _FakeUIA(
			role=_Role.LIST,
			className="class Dialogs::InnerWidget",
		)

		self.module.focusChatList()

		self.assertEqual(self.module._testUi.messages, ["Chat list is empty"])

	def test_alt_1_does_not_match_localized_name_without_class(self):
		self.module._testApi.foregroundObject = _FakeUIA(role=_Role.LIST, name="Chats")

		self.module.focusChatList()

		self.assertEqual(self.module._testUi.messages, ["Chat list not found"])

	def test_alt_1_contains_native_provider_query_failure(self):
		self.module._testApi.foregroundObject = _FakeUIA(failQuery=True)

		self.module.focusChatList()

		self.assertEqual(self.module._testUi.messages, ["Chat list not found"])

	def test_main_menu_is_detected_by_role_class_and_dialogs_chain(self):
		button = _FakeUIA(
			role=_Role.MENUBUTTON,
			name="主選單",
			className="class Ui::IconButton",
			automationId="class Window::MainWindow.class Dialogs::Widget.class Ui::RpWidget.class Ui::IconButton",
		)

		self.assertTrue(self.module.isTelegramMainMenuButton(button))

	def test_main_menu_regular_button_with_has_popup_is_supported(self):
		button = _FakeUIA(
			role=_Role.BUTTON,
			className="class Ui::IconButton",
			automationId="class Dialogs::Widget.class Ui::IconButton",
			states={_State.HASPOPUP},
		)

		self.assertTrue(self.module.isTelegramMainMenuButton(button))

	def test_other_menu_button_is_not_mistaken_for_main_menu(self):
		button = _FakeUIA(
			role=_Role.MENUBUTTON,
			className="class Ui::IconButton",
			automationId="class Calls::Panel.class Ui::IconButton",
		)

		self.assertFalse(self.module.isTelegramMainMenuButton(button))

	def test_alt_m_activates_first_matching_button_without_changing_name(self):
		button = _FakeUIA(
			role=_Role.BUTTON,
			name="主選單",
			className="class Ui::IconButton",
			automationId="class Dialogs::Widget.class Ui::RpWidget.class Ui::IconButton",
		)
		other = _FakeUIA(
			role=_Role.BUTTON,
			name="搜尋",
			className="class Ui::IconButton",
			automationId="class Dialogs::Widget.class Ui::RpWidget.class Ui::IconButton",
		)
		self.module._testApi.foregroundObject = _FakeUIA(children=[button, other])

		self.module.openMainMenu()

		self.assertEqual(button.actionCount, 1)
		self.assertEqual(other.actionCount, 0)
		self.assertEqual(button.name, "主選單")

	def test_alt_m_prefers_folder_sidebar_main_menu_over_search_button(self):
		search = _FakeUIA(
			role=_Role.BUTTON,
			name="搜尋",
			className="class Ui::IconButton",
			automationId="class Dialogs::Widget.class Ui::RpWidget.class Ui::IconButton",
		)
		sidebarMenu = _FakeUIA(
			role=_Role.BUTTON,
			name="主選單",
			className="class Ui::SideBarButton",
			automationId="class Ui::RpWidget.class Ui::SideBarButton",
		)
		self.module._testApi.foregroundObject = _FakeUIA(children=[search, sidebarMenu])

		self.module.openMainMenu()

		self.assertEqual(sidebarMenu.actionCount, 1)
		self.assertEqual(search.actionCount, 0)

	def test_point_lookup_accepts_both_main_menu_layouts(self):
		sidebarMenu = _FakeUIA(
			role=_Role.BUTTON,
			className="class Ui::SideBarButton",
			automationId="class MainWindow.class Ui::RpWidget.class Ui::SideBarButton",
		)
		dialogsMenu = _FakeUIA(
			role=_Role.BUTTON,
			className="class Ui::IconButton",
			automationId="class Dialogs::Widget.class Ui::RpWidget.class Ui::IconButton",
		)
		_FakeUIA(children=[sidebarMenu])
		_FakeUIA(children=[dialogsMenu])

		self.assertTrue(self.module._isRawTelegramMainMenuButton(sidebarMenu))
		self.assertTrue(self.module._isRawTelegramMainMenuButton(dialogsMenu))

	def test_point_lookup_rejects_offscreen_and_unrelated_buttons(self):
		offscreen = _FakeUIA(
			role=_Role.BUTTON,
			className="class Ui::SideBarButton",
			automationId="class MainWindow.class Ui::SideBarButton",
			isOffscreen=True,
		)
		unrelated = _FakeUIA(
			role=_Role.BUTTON,
			className="class Ui::IconButton",
			automationId="class Calls::Panel.class Ui::IconButton",
		)
		notAButton = _FakeUIA(role=_Role.LIST, className="class Ui::SideBarButton")
		for element in (offscreen, unrelated, notAButton):
			_FakeUIA(children=[element])

		self.assertFalse(self.module._isRawTelegramMainMenuButton(offscreen))
		self.assertFalse(self.module._isRawTelegramMainMenuButton(unrelated))
		self.assertFalse(self.module._isRawTelegramMainMenuButton(notAButton))

	def test_point_lookup_rejects_later_and_scrolled_sidebar_buttons(self):
		menu = _FakeUIA(
			role=_Role.BUTTON,
			className="class Ui::SideBarButton",
			automationId="class MainWindow.class Ui::RpWidget.class Ui::SideBarButton",
		)
		folder = _FakeUIA(
			role=_Role.BUTTON,
			className="class Ui::SideBarButton",
			automationId="class MainWindow.class Ui::RpWidget.class Ui::SideBarButton",
		)
		scrolledFolder = _FakeUIA(
			role=_Role.BUTTON,
			className="class Ui::SideBarButton",
			automationId=(
				"class MainWindow.class Ui::ScrollArea.class Ui::VerticalLayout.class Ui::SideBarButton"
			),
		)
		_FakeUIA(children=[menu, folder])
		_FakeUIA(children=[scrolledFolder])

		self.assertTrue(self.module._isRawTelegramMainMenuButton(menu))
		self.assertFalse(self.module._isRawTelegramMainMenuButton(folder))
		self.assertFalse(self.module._isRawTelegramMainMenuButton(scrolledFolder))

	def test_point_lookup_invokes_first_menu_without_subtree_query(self):
		menu = _FakeUIA(
			role=_Role.BUTTON,
			className="class Ui::IconButton",
			automationId="class Dialogs::Widget.class Ui::IconButton",
		)
		window = _FakeUIA(children=[menu], failQuery=True)
		window.location = types.SimpleNamespace(left=0, top=0, width=1200, height=800)
		self.module._testApi.foregroundObject = window
		self.module._uiaHandler().clientObject.ElementFromPoint = lambda point: menu

		self.module.openMainMenu()

		self.assertEqual(menu.actionCount, 1)
		self.assertEqual(self.module._testUi.messages, [])

	def test_standard_layout_samples_inside_the_40_pixel_toggle(self):
		menu = _FakeUIA(
			role=_Role.BUTTON,
			# Telegram 7.0.9 exposes neither property in the attached NVDA log.
			className="",
			automationId="",
		)
		searchControls = _FakeUIA(children=[menu], failQuery=True)
		searchControls.location = types.SimpleNamespace(left=0, top=0, width=1200, height=800)
		self.module._testApi.foregroundObject = searchControls
		self.module._uiaHandler().clientObject.ElementFromPoint = lambda point: (
			menu if 7 <= point.x <= 47 and 7 <= point.y <= 47 else searchControls
		)

		self.module.openMainMenu()

		self.assertEqual(menu.actionCount, 1)
		self.assertEqual(self.module._testUi.messages, [])

	def test_metadata_free_button_is_accepted_only_as_direct_point_hit(self):
		button = _FakeUIA(role=_Role.BUTTON)

		self.assertFalse(self.module._isRawTelegramMainMenuButton(button))
		self.assertTrue(self.module._isRawTelegramMainMenuButton(button, directTopLeftHit=True))

	def test_direct_standard_menu_ignores_flattened_prior_icon_sibling(self):
		priorTitleBarIcon = _FakeUIA(
			role=_Role.BUTTON,
			className="class Ui::IconButton",
			automationId="class MainWindow.class Ui::Platform::TitleWidget.class Ui::IconButton",
		)
		menu = _FakeUIA(
			role=_Role.BUTTON,
			className="class Ui::IconButton",
			automationId="class MainWindow.class Dialogs::Widget.class Ui::IconButton",
		)
		_FakeUIA(children=[priorTitleBarIcon, menu])

		self.assertTrue(self.module._isRawTelegramMainMenuButton(menu))
		self.assertTrue(self.module._isRawTelegramMainMenuButton(menu, directTopLeftHit=True))

	def test_point_lookup_checks_button_beside_transparent_overlay(self):
		overlay = _FakeUIA(
			role=_Role.GROUPING,
			className="class Ui::RpWidget",
			automationId="class Dialogs::Widget.class MenuUnderButton",
		)
		menu = _FakeUIA(
			role=_Role.BUTTON,
			className="class Ui::IconButton",
			automationId="class Dialogs::Widget.class Ui::IconButton",
		)
		# Telegram constructs the toggle first and the transparent hit area
		# second, then stacks the latter underneath visually.
		window = _FakeUIA(children=[menu, overlay], failQuery=True)
		window.location = types.SimpleNamespace(left=0, top=0, width=1200, height=800)
		self.module._testApi.foregroundObject = window
		self.module._uiaHandler().clientObject.ElementFromPoint = lambda point: overlay

		self.module.openMainMenu()

		self.assertEqual(menu.actionCount, 1)
		self.assertEqual(self.module._testUi.messages, [])

	def test_point_lookup_opens_compact_and_expanded_folder_sidebars(self):
		for sidebarWidth in (64, 240):
			with self.subTest(sidebarWidth=sidebarWidth):
				menu = _FakeUIA(
					role=_Role.BUTTON,
					className="class Ui::SideBarButton",
					automationId="class MainWindow.class Ui::RpWidget.class Ui::SideBarButton",
				)
				window = _FakeUIA(children=[menu], failQuery=True)
				window.location = types.SimpleNamespace(left=0, top=0, width=sidebarWidth + 900, height=800)
				self.module._testApi.foregroundObject = window
				self.module._uiaHandler().clientObject.ElementFromPoint = lambda point: menu

				self.module.openMainMenu()

				self.assertEqual(menu.actionCount, 1)
		self.assertEqual(self.module._testUi.messages, [])

	def test_point_action_failure_retries_with_subtree_button(self):
		stalePointButton = _FakeUIA(
			role=_Role.BUTTON,
			className="class Ui::IconButton",
			automationId="class Dialogs::Widget.class Ui::IconButton",
			failAction=True,
		)
		fallbackMenu = _FakeUIA(
			role=_Role.BUTTON,
			className="class Ui::IconButton",
			automationId="class Dialogs::Widget.class Ui::IconButton",
		)
		window = _FakeUIA(children=[fallbackMenu])
		window.location = types.SimpleNamespace(left=0, top=0, width=1200, height=800)
		self.module._testApi.foregroundObject = window
		self.module._uiaHandler().clientObject.ElementFromPoint = lambda point: stalePointButton

		self.module.openMainMenu()

		self.assertEqual(fallbackMenu.actionCount, 1)
		self.assertEqual(self.module._testUi.messages, [])

	def test_subtree_menu_query_returns_a_live_actionable_element(self):
		menu = _FakeUIA(
			role=_Role.BUTTON,
			className="class Ui::IconButton",
			automationId="class Dialogs::Widget.class Ui::IconButton",
		)
		window = _FakeUIA(children=[menu])
		window.location = types.SimpleNamespace(left=0, top=0, width=1200, height=800)
		window.FindFirstBuildCache = lambda *args: (_ for _ in ()).throw(
			AssertionError("action lookup must not return a cached-only element"),
		)
		self.module._testApi.foregroundObject = window
		self.module._uiaHandler().clientObject.ElementFromPoint = lambda point: window

		self.module.openMainMenu()

		self.assertEqual(menu.actionCount, 1)
		self.assertEqual(self.module._testUi.messages, [])

	def test_null_sidebar_query_falls_through_to_standard_icon_button(self):
		menu = _FakeUIA(
			role=_Role.BUTTON,
			className="class Ui::IconButton",
			automationId="class Dialogs::Widget.class Ui::IconButton",
		)
		window = _FakeUIA(children=[menu])
		originalFindFirst = window.FindFirst

		def findFirst(scope, condition):
			result = originalFindFirst(scope, condition)
			return result if result is not None else _FakeNullElement()

		window.FindFirst = findFirst

		self.assertIs(self.module._findTelegramMainMenuButton(window), menu)

	def test_point_lookup_treats_null_previous_sibling_as_tree_boundary(self):
		menu = _FakeUIA(
			role=_Role.BUTTON,
			className="class Ui::IconButton",
			automationId="class Dialogs::Widget.class Ui::IconButton",
		)
		window = _FakeUIA(children=[menu], failQuery=True)
		window.location = types.SimpleNamespace(left=0, top=0, width=1200, height=800)
		client = self.module._uiaHandler().clientObject
		baseWalker = client.RawViewWalker

		class NullTerminatedWalker:
			def GetParentElement(self, element):
				return baseWalker.GetParentElement(element) or _FakeNullElement()

			def GetPreviousSiblingElement(self, element):
				return baseWalker.GetPreviousSiblingElement(element) or _FakeNullElement()

			def GetNextSiblingElement(self, element):
				return baseWalker.GetNextSiblingElement(element) or _FakeNullElement()

		client.RawViewWalker = NullTerminatedWalker()
		self.addCleanup(setattr, client, "RawViewWalker", baseWalker)
		client.ElementFromPoint = lambda point: menu
		self.module._testApi.foregroundObject = window

		self.module.openMainMenu()

		self.assertEqual(menu.actionCount, 1)
		self.assertEqual(self.module._testUi.messages, [])

	def test_popup_foreground_uses_same_app_main_window(self):
		menu = _FakeUIA(
			role=_Role.BUTTON,
			className="class Ui::IconButton",
			automationId="class Dialogs::Widget.class Ui::IconButton",
		)
		mainWindow = _FakeUIA(className="class MainWindow", children=[menu])
		mainWindow.location = types.SimpleNamespace(left=0, top=0, width=1200, height=800)
		popup = _FakeUIA(className="class NotificationWindow")
		appModule = types.SimpleNamespace(appName="telegram")
		mainWindow.appModule = appModule
		popup.appModule = appModule
		self.module._testApi.foregroundObject = popup
		self.module._testApi.desktopObject.children = [mainWindow]
		self.module._uiaHandler().clientObject.ElementFromPoint = lambda point: menu

		self.module.openMainMenu()

		self.assertEqual(menu.actionCount, 1)
		self.assertEqual(self.module._testUi.messages, [])

	def test_point_lookup_falls_back_when_a_neighbouring_button_is_hit(self):
		menu = _FakeUIA(
			role=_Role.BUTTON,
			className="class Ui::IconButton",
			automationId="class Dialogs::Widget.class Ui::IconButton",
		)
		neighbour = _FakeUIA(
			role=_Role.BUTTON,
			className="class Ui::IconButton",
			automationId="class Dialogs::Widget.class Ui::IconButton",
		)
		window = _FakeUIA(children=[menu, neighbour])
		window.location = types.SimpleNamespace(left=0, top=0, width=1200, height=800)
		self.module._testApi.foregroundObject = window
		self.module._uiaHandler().clientObject.ElementFromPoint = lambda point: neighbour

		self.module.openMainMenu()

		self.assertEqual(menu.actionCount, 1)
		self.assertEqual(neighbour.actionCount, 0)

	def test_alt_m_ignores_offscreen_button(self):
		button = _FakeUIA(
			role=_Role.BUTTON,
			className="class Ui::IconButton",
			automationId="class Dialogs::Widget.class Ui::IconButton",
			isOffscreen=True,
		)
		self.module._testApi.foregroundObject = _FakeUIA(children=[button])

		self.module.openMainMenu()

		self.assertEqual(button.actionCount, 0)
		self.assertEqual(self.module._testUi.messages, ["Main menu is not available"])

	def test_alt_m_reports_when_main_menu_is_unavailable(self):
		self.module._testApi.foregroundObject = _FakeUIA()

		self.module.openMainMenu()

		self.assertEqual(self.module._testUi.messages, ["Main menu is not available"])

	def test_alt_m_contains_provider_action_failure(self):
		button = _FakeUIA(
			role=_Role.BUTTON,
			className="class Ui::IconButton",
			automationId="class Dialogs::Widget.class Ui::IconButton",
			failAction=True,
		)
		self.module._testApi.foregroundObject = button

		self.module.openMainMenu()

		self.assertEqual(self.module._testUi.messages, ["Main menu is not available"])

	def test_shortcut_commands_do_not_expand_recursive_descendants(self):
		chat = _FakeUIA(role=_Role.LISTITEM, name="Alice")
		chatList = _FakeUIA(
			role=_Role.LIST,
			className="class Dialogs::InnerWidget",
			children=[chat],
		)
		self.module._testApi.foregroundObject = _FakeUIA(children=[chatList])

		self.module.focusChatList()

		self.assertTrue(chat.focused)

	def test_call_panel_names_the_action_it_performs(self):
		panel = _callPanel(incoming=True)
		self.module._testApi.foregroundObject = panel.window

		self.module.answerCall()

		self.assertEqual(panel.answer.actionCount, 1)
		self.assertEqual(self.module._testUi.messages, ["Accept"])

	def test_incoming_call_is_declined_rather_than_answered(self):
		panel = _callPanel(incoming=True)
		self.module._testApi.foregroundObject = panel.window

		self.module.endCall()

		self.assertEqual(panel.decline.actionCount, 1)
		self.assertEqual(panel.answer.actionCount, 0)
		self.assertEqual(self.module._testUi.messages, ["Decline"])

	def test_established_call_is_ended_by_the_shared_button(self):
		panel = _callPanel(incoming=False)
		self.module._testApi.foregroundObject = panel.window

		self.module.endCall()

		self.assertEqual(panel.answer.actionCount, 1)
		self.assertEqual(self.module._testUi.messages, ["End call"])

	def test_answer_never_hangs_up_an_established_call(self):
		panel = _callPanel(incoming=False)
		self.module._testApi.foregroundObject = panel.window

		self.module.answerCall()

		self.assertEqual(panel.answer.actionCount, 0)
		self.assertEqual(self.module._testUi.messages, ["No incoming call"])

	def test_microphone_and_camera_are_told_apart_by_their_corner_button(self):
		panel = _callPanel(incoming=False)
		self.module._testApi.foregroundObject = panel.window

		self.module.toggleCallMicrophone()
		self.module.toggleCallCamera()

		self.assertEqual(panel.microphone.actionCount, 1)
		self.assertEqual(panel.camera.actionCount, 1)
		self.assertEqual(panel.screencast.actionCount, 0)
		self.assertEqual(panel.addPeople.actionCount, 0)
		self.assertEqual(self.module._testUi.messages, ["Mute", "Start video"])

	def test_device_selection_corner_buttons_are_never_pressed(self):
		panel = _callPanel(incoming=False)
		self.module._testApi.foregroundObject = panel.window

		self.module.toggleCallMicrophone()

		self.assertEqual(panel.audioDevice.actionCount, 0)
		self.assertEqual(panel.cameraDevice.actionCount, 0)

	def test_call_commands_reach_a_call_window_behind_the_foreground(self):
		panel = _callPanel(incoming=True)
		appModule = types.SimpleNamespace(appName="telegram")
		panel.window.appModule = appModule
		mainWindow = _FakeUIA(className="class MainWindow")
		mainWindow.appModule = appModule
		self.module._testApi.foregroundObject = mainWindow
		self.module._testApi.desktopObject.children = [panel.window]

		self.module.answerCall()

		self.assertEqual(panel.answer.actionCount, 1)

	def test_call_commands_report_when_no_call_is_running(self):
		self.module._testApi.foregroundObject = _FakeUIA()

		self.module.endCall()
		self.module.toggleCallMicrophone()
		self.module.toggleCallCamera()

		self.assertEqual(
			self.module._testUi.messages,
			["Not in a call", "Not in a call", "Not in a call"],
		)

	def test_call_command_contains_provider_action_failure(self):
		panel = _callPanel(incoming=False)
		panel.microphone.failAction = True
		self.module._testApi.foregroundObject = panel.window

		self.module.toggleCallMicrophone()

		self.assertEqual(self.module._testUi.messages, ["Not in a call"])

	def test_offscreen_call_buttons_do_not_shift_the_button_row(self):
		panel = _callPanel(incoming=True)
		# Telegram keeps the hidden screen-sharing and cancel buttons in its
		# tree while an incoming call rings.
		self.assertTrue(panel.screencast.isOffscreen)
		self.module._testApi.foregroundObject = panel.window

		self.module.endCall()

		self.assertEqual(panel.decline.actionCount, 1)

	def test_answer_does_not_start_a_pending_outgoing_call(self):
		# calls_panel.cpp Panel::updateHangupGeometry(), isWaitingUser branch:
		# a local outgoing call awaiting confirmation replaces the camera with
		# a cornerless "Start video" button in its slot, hides the microphone,
		# and the shared button reads "Start call" - Screencast, Decline and
		# Mute are all absent, leaving Start video - Cancel - Start call.
		width = _CALL_BUTTON_WIDTH
		left = 300
		startVideo = _callButton("Start video", left - width)
		cancel = _callButton("Cancel", left)
		startCall = _callButton("Start call", left + width)
		window = _FakeUIA(
			className="class Calls::Panel",
			children=[startVideo, cancel, startCall],
		)
		self.module._testApi.foregroundObject = window

		self.module.answerCall()

		self.assertEqual(startCall.actionCount, 0)
		self.assertEqual(cancel.actionCount, 0)
		self.assertEqual(startVideo.actionCount, 0)
		self.assertEqual(self.module._testUi.messages, ["No incoming call"])

	def test_end_call_still_cancels_a_pending_outgoing_call(self):
		# Cancelling the not-yet-placed call is a reasonable "end call", even
		# though Telegram's own label for this button is "Cancel".
		width = _CALL_BUTTON_WIDTH
		left = 300
		startVideo = _callButton("Start video", left - width)
		cancel = _callButton("Cancel", left)
		startCall = _callButton("Start call", left + width)
		window = _FakeUIA(
			className="class Calls::Panel",
			children=[startVideo, cancel, startCall],
		)
		self.module._testApi.foregroundObject = window

		self.module.endCall()

		self.assertEqual(cancel.actionCount, 1)
		self.assertEqual(startVideo.actionCount, 0)
		self.assertEqual(startCall.actionCount, 0)
		self.assertEqual(self.module._testUi.messages, ["Cancel"])

	def test_incomplete_pending_call_row_is_refused_rather_than_guessed(self):
		# The real pending-outgoing-call row always keeps the shared
		# Answer/Hangup/Redial button alongside Cancel (calls_panel.cpp never
		# toggles it off), and the microphone is hidden by the exact same flag
		# that shows the cornerless video trigger, so the two can never appear
		# together. A row missing the shared button while carrying a
		# microphone therefore does not match any real Telegram state, and
		# must not be treated as though Cancel were the shared button and the
		# video trigger were Cancel.
		width = _CALL_BUTTON_WIDTH
		left = 300
		startVideo = _callButton("Start video", left - width)
		cancel = _callButton("Cancel", left)
		muteDevice = _callButton("Speaker", left + width + 40)
		mute = _callButton("Mute", left + width, children=[muteDevice])
		window = _FakeUIA(
			className="class Calls::Panel",
			children=[startVideo, cancel, mute],
		)
		self.module._testApi.foregroundObject = window

		self.module.answerCall()
		self.module.endCall()

		self.assertEqual(cancel.actionCount, 0)
		self.assertEqual(startVideo.actionCount, 0)
		self.assertEqual(mute.actionCount, 0)
		self.assertEqual(
			self.module._testUi.messages,
			["No incoming call", "Not in a call"],
		)

	def test_app_module_leaves_the_commands_to_the_global_plugin(self):
		# Defining them here as well would put a second, identically described
		# entry in NVDA's Input Gestures dialog, where only one of the two can
		# be reassigned.
		self.assertFalse(
			[name for name in dir(self.module.AppModule) if name.startswith("script_")],
		)


# AutomationIds as Telegram Desktop 7.3.4 exposes them. A row carries its list's
# AutomationId, and NVDA gives neither of them a UIA class name, so these rows
# have none either.
_MAIN_WIDGET_ID = (
	"class Core::Sandbox.class MainWindow.class Ui::RpWidget.class Ui::RpWidget.class MainWidget"
)
_CHAT_VIEW_LIST_ID = (
	f"{_MAIN_WIDGET_ID}.class HistoryView::ChatWidget.class Ui::ElasticScroll.class HistoryView::ListWidget"
)
_CLASSIC_HISTORY_LIST_ID = (
	f"{_MAIN_WIDGET_ID}.class HistoryWidget.class Ui::ScrollArea.qt_scrollarea_viewport.class HistoryInner"
)
_CHAT_LIST_ID = (
	f"{_MAIN_WIDGET_ID}.class Dialogs::Widget.class Ui::ElasticScroll.class Ui::VerticalLayout"
	".class Dialogs::InnerWidget"
)


def _messageRow(name, listId=_CHAT_VIEW_LIST_ID):
	row = _FakeUIA(role=_Role.LISTITEM, name=name, automationId=listId)
	_FakeUIA(role=_Role.LIST, automationId=listId, children=[row])
	return row


class TelegramMessageLinkTests(unittest.TestCase):
	def setUp(self):
		self.module = _loadTelegramModule()
		self.opened = []
		self.module.os = types.SimpleNamespace(startfile=self.opened.append)

	def test_links_are_found_in_reading_order_without_trailing_punctuation(self):
		links = self.module.linksFromMessageText(
			"See https://example.com/Path?a=1. Mail me@test.org, visit www.nvda.org or example.com",
		)

		self.assertEqual(
			links,
			(
				"https://example.com/Path?a=1",
				"mailto:me@test.org",
				"https://www.nvda.org",
				"https://example.com",
			),
		)

	def test_balanced_brackets_stay_part_of_the_link(self):
		links = self.module.linksFromMessageText("(see https://en.wikipedia.org/wiki/Foo_(bar)).")

		self.assertEqual(links, ("https://en.wikipedia.org/wiki/Foo_(bar)",))

	def test_only_scheme_and_host_are_folded_when_removing_duplicates(self):
		links = self.module.linksFromMessageText(
			"https://Example.com/A https://example.com/A https://example.com/a",
		)

		self.assertEqual(links, ("https://Example.com/A", "https://example.com/a"))

	def test_file_names_and_paths_are_never_links(self):
		links = self.module.linksFromMessageText(
			"report.pdf C:\\Windows\\notepad.exe file:///C:/tool.exe \\\\server\\share\\tool.exe ftp://host/x",
		)

		self.assertEqual(links, ())

	def test_logged_links_keep_only_scheme_and_host(self):
		self.assertEqual(
			self.module._redactedLink("https://user:secret@host.example/reset?token=abc#f"),
			"https://host.example",
		)
		self.assertEqual(self.module._redactedLink("mailto:someone@example.com"), "mailto:")

	def test_other_schemes_are_refused_even_if_asked_to_open_them(self):
		self.module._openMessageLink("file:///C:/tool.exe")

		self.assertEqual(self.opened, [])
		self.assertEqual(self.module._testUi.messages, ["Unable to open link"])

	def test_outside_a_message_ctrl_enter_is_left_to_telegram(self):
		self.module._testApi.focusObject = _FakeUIA(role=_Role.BUTTON, name="https://example.com")

		self.assertFalse(self.module.showMessageLinks())
		self.assertEqual(self.opened, [])

	def test_a_chat_in_the_chat_list_is_not_a_message(self):
		self.module._testApi.focusObject = _messageRow("Saved Messages\nhttps://example.com", _CHAT_LIST_ID)

		self.assertFalse(self.module.showMessageLinks())
		self.assertEqual(self.opened, [])

	def test_a_single_link_opens_directly(self):
		self.module._testApi.focusObject = _messageRow("Try https://example.com now")

		self.assertTrue(self.module.showMessageLinks())
		self.assertEqual(self.opened, ["https://example.com"])

	def test_a_message_in_the_classic_chat_view_opens_its_link(self):
		self.module._testApi.focusObject = _messageRow(
			"Ken\nhttps://example.com/a\nReceived 2:55 PM",
			_CLASSIC_HISTORY_LIST_ID,
		)

		self.assertTrue(self.module.showMessageLinks())
		self.assertEqual(self.opened, ["https://example.com/a"])

	def test_a_message_without_links_says_so(self):
		self.module._testApi.focusObject = _messageRow("Just words, report.pdf")

		self.assertTrue(self.module.showMessageLinks())
		self.assertEqual(self.opened, [])
		self.assertEqual(self.module._testUi.messages, ["No links in this message"])

	def test_several_links_open_a_chooser(self):
		self.module._testApi.focusObject = _messageRow("https://a.example/x and https://b.example/y")
		shown = []
		self.module._showMessageLinksMenu = shown.append

		self.assertTrue(self.module.showMessageLinks())
		self.assertEqual(shown, [("https://a.example/x", "https://b.example/y")])
		self.assertEqual(self.opened, [])


def _describedMessageRow(name, cells, listId=_CHAT_VIEW_LIST_ID):
	"""Build a message row as history_inner_widget_accessibility.cpp describes it.

	``name`` is the row's whole description, one line per part of the message,
	and ``cells`` holds one (identifier, text) pair per part, in Telegram's
	column order. Since Telegram 7.5.4 the identifier is the cell's AutomationId
	and the text is its name; the translated column title is its description.
	"""
	row = _FakeUIA(
		role=_Role.LISTITEM,
		name=name,
		automationId=listId,
		children=[_FakeUIA(automationId=identifier, name=text) for identifier, text in cells],
	)
	_FakeUIA(role=_Role.LIST, automationId=listId, children=[row])
	return row


# A received reply, as Telegram describes it and its cells.
_RECEIVED_REPLY_NAME = "Alice\nIn reply to Bob: Meet at 10:30?\nSounds good\nReceived at 2:55 PM"
_RECEIVED_REPLY_CELLS = [
	("sender", "Alice"),
	("reply", "In reply to Bob: Meet at 10:30?"),
	("message", "Sounds good"),
	("delivery", "Received"),
	("time", "at 2:55 PM"),
]


class TelegramReplyReadingTests(unittest.TestCase):
	def setUp(self):
		self.module = _loadTelegramModule()

	def _spokenName(self, row):
		self.module.AppModule().event_gainFocus(row, lambda: None)
		return row.name

	def _leftArrow(self, row):
		self.module._testApi.focusObject = row
		return self.module.reportReplyQuote()

	def test_a_reply_is_read_as_who_it_answers_without_the_quote(self):
		row = _describedMessageRow(_RECEIVED_REPLY_NAME, _RECEIVED_REPLY_CELLS)

		self.assertEqual(self._spokenName(row), "Alice\nIn reply to Bob\nSounds good\nReceived at 2:55 PM")

	def test_left_arrow_reads_the_name_and_the_original_message(self):
		self.assertTrue(self._leftArrow(_describedMessageRow(_RECEIVED_REPLY_NAME, _RECEIVED_REPLY_CELLS)))
		self.assertEqual(self.module._testUi.messages, ["Bob: Meet at 10:30?"])

	def test_the_reply_is_found_whatever_telegrams_display_language(self):
		row = _describedMessageRow(
			"愛麗絲\n回覆 小明：明天見\n好\n已接收 下午 2:55",
			[
				("sender", "愛麗絲"),
				("reply", "回覆 小明：明天見"),
				("message", "好"),
				("delivery", "已接收"),
				("time", "下午 2:55"),
			],
		)

		self.assertEqual(self._spokenName(row), "愛麗絲\n回覆 小明\n好\n已接收 下午 2:55")
		self.assertTrue(self._leftArrow(row))
		self.assertEqual(self.module._testUi.messages, ["小明: 明天見"])

	def test_left_arrow_reads_the_name_alone_in_every_known_language(self):
		for wording in self.module._REPLY_WORDINGS:
			with self.subTest(wording=wording):
				self.module._testUi.messages.clear()
				reply = wording.format(name="Bob Lee", text="Meet at 10:30: room 2\nOK?")
				row = _describedMessageRow(
					f"Alice\n{reply}\nHi\nReceived at 2:55 PM",
					[("sender", "Alice"), ("reply", reply), ("message", "Hi"), ("delivery", "Received")],
				)

				self.assertTrue(self._leftArrow(row))
				self.assertEqual(self.module._testUi.messages, ["Bob Lee: Meet at 10:30: room 2\nOK?"])

	def test_left_arrow_keeps_telegrams_wording_in_an_unknown_language(self):
		reply = "Responde al Bob: saluton"
		row = _describedMessageRow(f"Alice\n{reply}\nHi", [("sender", "Alice"), ("reply", reply)])

		self.assertTrue(self._leftArrow(row))
		self.assertEqual(self.module._testUi.messages, [reply])

	def test_an_original_without_text_is_read_as_whose_it_is(self):
		row = _describedMessageRow(
			"Alice\nIn reply to Bob: \nThanks\nReceived at 2:55 PM",
			[
				("sender", "Alice"),
				("reply", "In reply to Bob: "),
				("message", "Thanks"),
				("delivery", "Received"),
				("time", "at 2:55 PM"),
			],
		)

		self.assertTrue(self._leftArrow(row))
		self.assertEqual(self.module._testUi.messages, ["Bob:"])

	def test_a_sent_reply_keeps_its_read_state_and_sender(self):
		self.module._testConfig.conf = {"telegramDesktop": {"omitSeen": False, "sayYou": False}}
		for readState in ("Seen", "Not seen"):
			with self.subTest(readState=readState):
				row = _describedMessageRow(
					f"{readState}\nMe\nIn reply to Bob: Lunch?\nSure\nSent at 2:55 PM",
					[
						("seen", readState),
						("sender", "Me"),
						("reply", "In reply to Bob: Lunch?"),
						("message", "Sure"),
						("delivery", "Sent"),
						("time", "at 2:55 PM"),
					],
				)

				self.assertEqual(
					self._spokenName(row), f"{readState}\nMe\nIn reply to Bob\nSure\nSent at 2:55 PM"
				)

	def test_a_quote_over_several_lines_is_left_out_whole(self):
		row = _describedMessageRow(
			"Alice\nIn reply to Bob: first line\nsecond line\nAgreed\nReceived at 2:55 PM",
			[
				("sender", "Alice"),
				("reply", "In reply to Bob: first line\nsecond line"),
				("message", "Agreed"),
				("delivery", "Received"),
				("time", "at 2:55 PM"),
			],
		)

		self.assertEqual(self._spokenName(row), "Alice\nIn reply to Bob\nAgreed\nReceived at 2:55 PM")
		self.assertTrue(self._leftArrow(row))
		self.assertEqual(self.module._testUi.messages, ["Bob: first line\nsecond line"])

	def test_left_arrow_reads_a_long_quote_to_its_end(self):
		# Telegram puts the whole text or caption of the quoted message in the
		# cell, up to its 4096 character limit, so none of it may be dropped.
		quote = "Photo, " + "\n".join(f"line {number}: details" for number in range(200))
		reply = f"In reply to Bob: {quote}"
		row = _describedMessageRow(
			f"Alice\n{reply}\nOK\nReceived at 2:55 PM",
			[
				("sender", "Alice"),
				("reply", reply),
				("message", "OK"),
				("delivery", "Received"),
				("time", "at 2:55 PM"),
			],
		)

		self.assertEqual(self._spokenName(row), "Alice\nIn reply to Bob\nOK\nReceived at 2:55 PM")
		self.assertTrue(self._leftArrow(row))
		self.assertEqual(self.module._testUi.messages, [f"Bob: {quote}"])

	def test_a_colon_in_the_quote_does_not_cut_the_name(self):
		row = _describedMessageRow(
			"Alice\nIn reply to Bob: Meet at 10:30: room 2\nOK\nReceived at 2:55 PM",
			[
				("sender", "Alice"),
				("reply", "In reply to Bob: Meet at 10:30: room 2"),
				("message", "OK"),
				("delivery", "Received"),
				("time", "at 2:55 PM"),
			],
		)

		self.assertEqual(self._spokenName(row), "Alice\nIn reply to Bob\nOK\nReceived at 2:55 PM")

	def test_left_arrow_loses_nothing_when_the_name_has_a_colon(self):
		# The line alone cannot tell where a name with a colon ends: the spoken
		# name stops at its first colon, but Left Arrow must give all of it.
		row = _describedMessageRow(
			"Alice\nIn reply to Re: Bob: hello\nOK\nReceived at 2:55 PM",
			[
				("sender", "Alice"),
				("reply", "In reply to Re: Bob: hello"),
				("message", "OK"),
				("delivery", "Received"),
				("time", "at 2:55 PM"),
			],
		)

		self.assertEqual(self._spokenName(row), "Alice\nIn reply to Re\nOK\nReceived at 2:55 PM")
		self.assertTrue(self._leftArrow(row))
		self.assertEqual(self.module._testUi.messages, ["Re: Bob: hello"])

	def test_a_reply_with_media_is_shortened(self):
		row = _describedMessageRow(
			"Alice\nIn reply to Bob: Where?\nPhoto, 1280x720\nReceived at 2:55 PM",
			[
				("sender", "Alice"),
				("reply", "In reply to Bob: Where?"),
				("media_type", "Photo"),
				("dimensions", "1280x720"),
				("delivery", "Received"),
				("time", "at 2:55 PM"),
			],
		)

		self.assertEqual(
			self._spokenName(row), "Alice\nIn reply to Bob\nPhoto, 1280x720\nReceived at 2:55 PM"
		)

	def test_a_message_text_with_a_colon_is_not_a_reply(self):
		row = _describedMessageRow(
			"Alice\nNote: bring snacks\nReceived at 2:55 PM\nReactions: 👍",
			[
				("sender", "Alice"),
				("message", "Note: bring snacks"),
				("delivery", "Received"),
				("time", "at 2:55 PM"),
				("reactions", "👍"),
			],
		)

		self.assertEqual(
			self._spokenName(row), "Alice\nNote: bring snacks\nReceived at 2:55 PM\nReactions: 👍"
		)
		self.assertTrue(self._leftArrow(row))
		self.assertEqual(self.module._testUi.messages, ["Not a reply"])

	def test_a_link_preview_is_not_a_reply(self):
		# Telegram describes a message with a link preview twice: once as its
		# media, on a line of its own, and again as its text.
		name = (
			"Alice\nRead: https://example.com\nExample: Example Domain\nRead: https://example.com"
			"\nReceived at 2:55 PM"
		)
		row = _describedMessageRow(
			name,
			[
				("sender", "Alice"),
				("media_type", "Read: https://example.com"),
				("message", "Read: https://example.com"),
				("delivery", "Received"),
				("time", "at 2:55 PM"),
				("website", "Example"),
				("web_title", "Example Domain"),
			],
		)

		self.assertEqual(self._spokenName(row), name)

	def test_a_sender_name_with_a_colon_is_not_a_reply(self):
		name = "Re: Alice\nhello\nReceived at 2:55 PM"
		row = _describedMessageRow(
			name,
			[("sender", "Re: Alice"), ("message", "hello"), ("delivery", "Received"), ("time", "at 2:55 PM")],
		)

		self.assertEqual(self._spokenName(row), name)

	def test_a_forwarded_message_is_not_a_reply(self):
		name = "Alice\nForwarded from News\nHeadline: rain\nReceived at 2:55 PM"
		row = _describedMessageRow(
			name,
			[
				("sender", "Alice"),
				("forward", "Forwarded from News"),
				("message", "Headline: rain"),
				("delivery", "Received"),
				("time", "at 2:55 PM"),
				("forward_date", "11/1/26 9:00 AM"),
			],
		)

		self.assertEqual(self._spokenName(row), name)

	def test_a_forward_source_with_a_colon_is_not_a_reply(self):
		name = "Alice\nForwarded from News: Local\nRain today\nReceived at 2:55 PM"
		row = _describedMessageRow(
			name,
			[
				("sender", "Alice"),
				("forward", "Forwarded from News: Local"),
				("message", "Rain today"),
				("delivery", "Received"),
				("time", "at 2:55 PM"),
			],
		)

		self.assertEqual(self._spokenName(row), name)
		self.assertTrue(self._leftArrow(row))
		self.assertEqual(self.module._testUi.messages, ["Not a reply"])

	def test_a_reply_worded_without_a_colon_is_read_in_full(self):
		name = "Alice\nBob wrote hello\nHi\nReceived at 2:55 PM"
		row = _describedMessageRow(
			name,
			[
				("sender", "Alice"),
				("reply", "Bob wrote hello"),
				("message", "Hi"),
				("delivery", "Received"),
				("time", "at 2:55 PM"),
			],
		)

		self.assertEqual(self._spokenName(row), name)
		self.assertTrue(self._leftArrow(row))
		self.assertEqual(self.module._testUi.messages, ["Bob wrote hello"])

	def test_a_message_repeating_its_reply_line_keeps_its_own_text(self):
		line = "In reply to Bob: hi"
		row = _describedMessageRow(
			f"Alice\n{line}\n{line}\nReceived at 2:55 PM",
			[
				("sender", "Alice"),
				("reply", line),
				("message", line),
				("delivery", "Received"),
				("time", "at 2:55 PM"),
			],
		)

		self.assertEqual(self._spokenName(row), f"Alice\nIn reply to Bob\n{line}\nReceived at 2:55 PM")

	def test_without_cells_the_message_is_read_in_full(self):
		row = _describedMessageRow(_RECEIVED_REPLY_NAME, [])

		self.assertEqual(self._spokenName(row), _RECEIVED_REPLY_NAME)

	def _readReplies(self, reading):
		self.module._testConfig.conf = {"telegramDesktop": {"replyReading": reading}}

	def test_telegrams_default_reading_is_left_unchanged(self):
		self._readReplies("telegram")
		row = _describedMessageRow(_RECEIVED_REPLY_NAME, _RECEIVED_REPLY_CELLS)

		self.assertEqual(self._spokenName(row), _RECEIVED_REPLY_NAME)

	def test_like_line_mr_the_original_follows_the_reply(self):
		self._readReplies("lineMR")
		row = _describedMessageRow(_RECEIVED_REPLY_NAME, _RECEIVED_REPLY_CELLS)

		self.assertEqual(
			self._spokenName(row),
			"Alice\nIn reply to Bob\nSounds good\nOriginal message: Meet at 10:30?\nReceived at 2:55 PM",
		)

	def test_like_line_mr_the_original_comes_before_time_and_reactions(self):
		# A line of the reply that opens like Telegram's status line is not it.
		self._readReplies("lineMR")
		row = _describedMessageRow(
			"Seen\nMe\nIn reply to Bob: a\nb\nSent it\nSent by mail\nSent edited at 2:55 PM\nReactions: 👍",
			[
				("seen", "Seen"),
				("sender", "Me"),
				("reply", "In reply to Bob: a\nb"),
				("message", "Sent it\nSent by mail"),
				("delivery", "Sent"),
				("edited", "edited"),
				("time", "at 2:55 PM"),
				("reactions", "👍"),
			],
		)

		self.assertEqual(
			self._spokenName(row),
			"You\nIn reply to Bob\nSent it\nSent by mail\nOriginal message: a\nb"
			"\nSent edited at 2:55 PM\nReactions: 👍",
		)

	def test_like_line_mr_a_reply_worded_without_a_colon_loses_nothing(self):
		self._readReplies("lineMR")
		row = _describedMessageRow(
			"Alice\nBob wrote hello\nHi\nReceived at 2:55 PM",
			[("sender", "Alice"), ("reply", "Bob wrote hello"), ("message", "Hi"), ("delivery", "Received")],
		)

		self.assertEqual(
			self._spokenName(row), "Alice\nHi\nOriginal message: Bob wrote hello\nReceived at 2:55 PM"
		)

	def test_like_line_mr_an_original_without_text_is_not_mentioned(self):
		self._readReplies("lineMR")
		row = _describedMessageRow(
			"Alice\nIn reply to Bob: \nThanks\nReceived at 2:55 PM",
			[
				("sender", "Alice"),
				("reply", "In reply to Bob: "),
				("message", "Thanks"),
				("delivery", "Received"),
			],
		)

		self.assertEqual(self._spokenName(row), "Alice\nIn reply to Bob\nThanks\nReceived at 2:55 PM")

	def test_like_line_mr_a_message_that_is_not_a_reply_is_unchanged(self):
		self._readReplies("lineMR")
		name = "Alice\nNote: bring snacks\nReceived at 2:55 PM"
		row = _describedMessageRow(
			name, [("sender", "Alice"), ("message", "Note: bring snacks"), ("delivery", "Received")]
		)

		self.assertEqual(self._spokenName(row), name)

	def test_left_arrow_reads_the_original_however_replies_are_read(self):
		for reading in ("telegram", "unigram", "lineMR"):
			with self.subTest(reading=reading):
				self._readReplies(reading)
				self.module._testUi.messages.clear()

				self.assertTrue(
					self._leftArrow(_describedMessageRow(_RECEIVED_REPLY_NAME, _RECEIVED_REPLY_CELLS))
				)
				self.assertEqual(self.module._testUi.messages, ["Bob: Meet at 10:30?"])

	def test_left_arrow_is_left_to_nvda_away_from_messages(self):
		for focus in (
			_FakeUIA(role=_Role.BUTTON, name="Send"),
			_messageRow("Saved Messages", _CHAT_LIST_ID),
		):
			with self.subTest(focus=focus.name):
				self.module._testApi.focusObject = focus

				self.assertFalse(self.module.isOnMessage())
				self.assertFalse(self.module.reportReplyQuote())

	def test_left_arrow_works_in_the_classic_chat_view(self):
		row = _describedMessageRow(_RECEIVED_REPLY_NAME, _RECEIVED_REPLY_CELLS, _CLASSIC_HISTORY_LIST_ID)

		self.assertTrue(self._leftArrow(row))
		self.assertEqual(self.module._testUi.messages, ["Bob: Meet at 10:30?"])

	def test_a_chat_list_row_is_never_shortened(self):
		name = "Bob\nAlice: In reply to Bob: hi"
		row = _messageRow(name, _CHAT_LIST_ID)

		self.assertEqual(self._spokenName(row), name)


def _sentMessage(readState="Seen", text="hello"):
	return _describedMessageRow(
		f"{readState}\nMe\n{text}\nSent at 2:55 PM",
		[
			("seen", readState),
			("sender", "Me"),
			("message", text),
			("delivery", "Sent"),
			("time", "at 2:55 PM"),
		],
	)


class _ReadingTestCase(unittest.TestCase):
	def setUp(self):
		self.module = _loadTelegramModule()

	def _set(self, **settings):
		self.module._testConfig.conf = {"telegramDesktop": settings}

	def _spokenName(self, row):
		self.module.AppModule().event_gainFocus(row, lambda: None)
		return row.name


class TelegramMessageReadingTests(_ReadingTestCase):
	def test_seen_is_left_out_and_the_sender_is_you(self):
		self.assertEqual(self._spokenName(_sentMessage()), "You\nhello\nSent at 2:55 PM")

	def test_not_seen_is_always_said_first(self):
		self.assertEqual(self._spokenName(_sentMessage("Not seen")), "Not seen\nYou\nhello\nSent at 2:55 PM")

	def test_seen_is_left_out_in_every_language_but_not_an_unknown_word(self):
		for word, spoken in (
			("已讀", "You"),
			("Просмотрено", "You"),
			("未讀", "未讀\nYou"),
			("Vidita", "Vidita\nYou"),
		):
			with self.subTest(word=word):
				self.assertEqual(self._spokenName(_sentMessage(word)), f"{spoken}\nhello\nSent at 2:55 PM")

	def test_seen_is_learned_from_its_label_in_any_other_language(self):
		notSeen = _sentMessage("Ne vidita")
		notSeen.children[0].description = "Vidita"
		self.assertEqual(self._spokenName(notSeen), "Ne vidita\nYou\nhello\nSent at 2:55 PM")
		seen = _sentMessage("Vidita")
		seen.children[0].description = "Vidita"
		self.assertEqual(self._spokenName(seen), "You\nhello\nSent at 2:55 PM")

		# The chat list has the same word, but no label to know it by.
		self._set(omitChatStatus=True)
		chat = _describedMessageRow(
			"Alice, Vidita, ok, at 2:55 PM",
			[("name", "Alice"), ("message", "ok"), ("delivery", "Vidita"), ("time", "2:55 PM")],
			_CHAT_LIST_ID,
		)
		self.assertEqual(self._spokenName(chat), "Alice, ok, at 2:55 PM")

	def test_the_reply_command_is_learned_from_the_label_of_a_reply(self):
		row = _describedMessageRow(_RECEIVED_REPLY_NAME, _RECEIVED_REPLY_CELLS)
		row.children[1].description = "Respondi"
		self._spokenName(row)

		self.assertEqual(self.module._learnedReplyCommands, {"Respondi"})

	def test_every_adjustment_can_be_turned_off(self):
		self._set(omitSeen=False, sayYou=False, textBeforeMedia=False, replyReading="telegram")
		row = _sentMessage()
		name = row.name

		self.assertEqual(self._spokenName(row), name)

	def test_a_message_text_equal_to_a_removed_line_is_kept(self):
		self.assertEqual(self._spokenName(_sentMessage(text="Seen\nMe")), "You\nSeen\nMe\nSent at 2:55 PM")

	def _received(self, sender="Alice"):
		return _describedMessageRow(
			f"{sender}\nhi\nReceived at 2:55 PM",
			[("sender", sender), ("message", "hi"), ("delivery", "Received"), ("time", "at 2:55 PM")],
		)

	def test_sender_names_follow_the_setting(self):
		self.module._testApi.foregroundObject = types.SimpleNamespace(windowHandle=1)
		self.module._testWinUser.title = "(3) \u2068Alice\u2069 \u2013 (12)"
		for setting, sent, received in (
			("all", "You\n", "Alice\n"),
			("sent", "You\n", ""),
			("received", "", "Alice\n"),
			("none", "", ""),
		):
			with self.subTest(setting=setting):
				self._set(senderNames=setting)
				self.assertEqual(self._spokenName(_sentMessage()), f"{sent}hello\nSent at 2:55 PM")
				self.assertEqual(self._spokenName(self._received()), f"{received}hi\nReceived at 2:55 PM")

	def test_group_members_are_always_named(self):
		self._set(senderNames="none")
		self.module._testApi.foregroundObject = types.SimpleNamespace(windowHandle=1)
		for title in ("Alice and friends", "Friends \u2013 (2)", ""):
			with self.subTest(title=title):
				self.module._testWinUser.title = title
				self.assertEqual(self._spokenName(self._received()), "Alice\nhi\nReceived at 2:55 PM")

	def test_a_member_with_the_name_of_the_group_is_named(self):
		self._set(senderNames="none")
		self.module._testApi.foregroundObject = types.SimpleNamespace(windowHandle=1)
		self.module._testWinUser.title = "Alice \u2013 (12)"
		bob, alice = self._received("Bob"), self._received()
		_FakeUIA(role=_Role.LIST, automationId=_CHAT_VIEW_LIST_ID, children=[bob, alice])

		self.assertEqual(self._spokenName(bob), "Bob\nhi\nReceived at 2:55 PM")
		self.assertEqual(self._spokenName(alice), "Alice\nhi\nReceived at 2:55 PM")

		# A private chat with a person of that name has a message list of its own.
		self.assertEqual(self._spokenName(self._received()), "hi\nReceived at 2:55 PM")

	def test_the_open_chat_is_known_from_every_form_of_the_title(self):
		self.module._testApi.foregroundObject = types.SimpleNamespace(windowHandle=1)
		for title in ("Alice", "(1) Alice", "Alice \u2013 (4)", "(1) Alice @ Me Two (4)"):
			with self.subTest(title=title):
				self.module._testWinUser.title = title
				self.assertTrue(self.module._titleNames(self.module._chatTitle(), "Alice"))

	def _video(self):
		return _describedMessageRow(
			"Alice\nVideo, Not downloaded, clip.mp4, 01:00, 12.4 MB\nLook\nat this\nReceived at 2:55 PM",
			[
				("sender", "Alice"),
				("media_type", "Video"),
				("download", "Not downloaded"),
				("filename", "clip.mp4"),
				("duration", "01:00"),
				("file_size", "12.4 MB"),
				("message", "Look\nat this"),
				("delivery", "Received"),
				("time", "at 2:55 PM"),
				("spoiler", "Hidden media"),
			],
		)

	def test_a_caption_is_read_before_its_media_only_when_asked(self):
		row = self._video()
		name = row.name
		self.assertEqual(self._spokenName(row), name)
		self._set(textBeforeMedia=True)
		self.assertEqual(
			self._spokenName(self._video()),
			"Alice\nLook\nat this\nVideo, Not downloaded, clip.mp4, 01:00, 12.4 MB\nReceived at 2:55 PM",
		)

	def test_a_hidden_photo_is_read_after_its_caption(self):
		self._set(textBeforeMedia=True)
		row = _describedMessageRow(
			"Alice\nPhoto, Hidden media, 1280x720\nLook\nReceived at 2:55 PM",
			[
				("sender", "Alice"),
				("media_type", "Photo"),
				("dimensions", "1280x720"),
				("message", "Look"),
				("delivery", "Received"),
				("spoiler", "Hidden media"),
			],
		)

		self.assertEqual(
			self._spokenName(row), "Alice\nLook\nPhoto, Hidden media, 1280x720\nReceived at 2:55 PM"
		)

	def test_a_failed_cell_query_keeps_telegrams_reading(self):
		row = _sentMessage()
		name = row.name
		row.failQuery = True

		self.assertEqual(self._spokenName(row), name)


class TelegramChatReadingTests(_ReadingTestCase):
	_GROUP = [
		("type", "Group"),
		("name", "Friends, old"),
		("muted", "Muted"),
		("pinned", "Pinned"),
		("unread", "2 new messages"),
		("sender", "Bob"),
		("message", "Received, Muted"),
		("delivery", "Received"),
		("reactions", "👍 2"),
		("time", "2:55 PM"),
	]
	_GROUP_NAME = (
		"Group, Friends, old, Muted, Pinned, 2 new messages, Bob: Received, Muted, Reactions: 👍 2"
		", Received, at 2:55 PM"
	)

	def _chat(self, name, cells):
		return _describedMessageRow(name, cells, _CHAT_LIST_ID)

	def test_the_chat_list_is_unchanged_by_default(self):
		row = self._chat(self._GROUP_NAME, self._GROUP)
		row.failQuery = True

		self.assertEqual(self._spokenName(row), self._GROUP_NAME)

	def test_received_is_left_out_but_not_from_the_message(self):
		self._set(omitChatStatus=True)

		self.assertEqual(
			self._spokenName(self._chat(self._GROUP_NAME, self._GROUP)),
			self._GROUP_NAME.replace("Reactions: 👍 2, Received, at", "Reactions: 👍 2, at"),
		)

	def test_only_seen_is_left_out_of_ones_own_last_message(self):
		self._set(omitChatStatus=True)
		for state, spoken in (
			("Seen", "Alice, ok, at 2:55 PM"),
			("Not seen", "Alice, Not seen, ok, at 2:55 PM"),
		):
			with self.subTest(state=state):
				row = self._chat(
					f"Alice, {state}, ok, at 2:55 PM",
					[("name", "Alice"), ("message", "ok"), ("delivery", state), ("time", "2:55 PM")],
				)
				self.assertEqual(self._spokenName(row), spoken)

	def test_received_is_left_out_of_a_message_without_text(self):
		self._set(omitChatStatus=True)
		row = self._chat(
			"Alice, Received, at 2:55 PM", [("name", "Alice"), ("delivery", "Received"), ("time", "2:55 PM")]
		)

		self.assertEqual(self._spokenName(row), "Alice, at 2:55 PM")

	def test_ones_own_message_without_text_is_unchanged(self):
		# Telegram joins the state of one's own message to its text, so without a
		# text the name of the row has no state, though the cell is still there.
		self._set(omitChatStatus=True)
		for state in ("Seen", "Not seen", "Sending", "Failed"):
			with self.subTest(state=state):
				row = self._chat(
					"Alice, at 2:55 PM", [("name", "Alice"), ("delivery", state), ("time", "2:55 PM")]
				)
				self.assertEqual(self._spokenName(row), "Alice, at 2:55 PM")

	def test_the_type_goes_where_the_setting_puts_it(self):
		for position, start in (("afterName", "Friends, old, Group, Muted"), ("none", "Friends, old, Muted")):
			with self.subTest(position=position):
				self._set(chatTypePosition=position)
				self.assertEqual(
					self._spokenName(self._chat(self._GROUP_NAME, self._GROUP)),
					self._GROUP_NAME.replace("Group, Friends, old, Muted", start),
				)

	def test_muted_can_be_left_out(self):
		self._set(sayMutedChats=False)

		self.assertEqual(
			self._spokenName(self._chat(self._GROUP_NAME, self._GROUP)),
			self._GROUP_NAME.replace("old, Muted, Pinned", "old, Pinned"),
		)

	def test_a_topic_is_left_as_telegram_reads_it(self):
		self._set(omitChatStatus=True, chatTypePosition="none", sayMutedChats=False)
		row = self._chat("Topic News", [("type", "Topic"), ("name", "News")])

		self.assertEqual(self._spokenName(row), "Topic News")

	def test_list_names_are_left_out_only_when_asked(self):
		chatList = _FakeUIA(role=_Role.LIST, automationId=_CHAT_LIST_ID)
		messageList = _FakeUIA(role=_Role.LIST, automationId=_CHAT_VIEW_LIST_ID)
		other = _FakeUIA(role=_Role.LIST, automationId="class Settings::List")
		self.assertFalse(self.module.omitsListName(chatList))
		self._set(omitListNames=True)

		self.assertTrue(self.module.omitsListName(chatList))
		self.assertTrue(self.module.omitsListName(messageList))
		self.assertFalse(self.module.omitsListName(other))
		self.assertFalse(self.module.omitsListName(_messageRow("hi")))

	def test_every_setting_has_a_default_that_matches_its_spec(self):
		self.assertEqual(set(self.module.CONFIG_SPEC), set(self.module._SETTING_DEFAULTS))
		for setting, default in self.module._SETTING_DEFAULTS.items():
			with self.subTest(setting=setting):
				expected = f'default="{default}")' if isinstance(default, str) else f"default={default})"
				self.assertTrue(self.module.CONFIG_SPEC[setting].endswith(expected))


_PLAYER_ID = f"{_MAIN_WIDGET_ID}.class Media::Player::Widget"


class TelegramNavigationTests(unittest.TestCase):
	def setUp(self):
		self.module = _loadTelegramModule()
		self.messages = self.module._testUi.messages

	def _window(self, *children):
		self.module._testApi.foregroundObject = _FakeUIA(className="MainWindow", children=children)

	def test_the_message_list_is_focused_in_both_chat_views(self):
		for listId in (_CHAT_VIEW_LIST_ID, _CLASSIC_HISTORY_LIST_ID):
			with self.subTest(listId=listId):
				chats = _FakeUIA(role=_Role.LIST, automationId=_CHAT_LIST_ID)
				hidden = _FakeUIA(role=_Role.LIST, automationId=listId, isOffscreen=True)
				target = _FakeUIA(role=_Role.LIST, automationId=listId)
				self._window(chats, hidden, target)

				self.module.focusMessageList()

				self.assertTrue(target.focused)
				self.assertFalse(chats.focused or hidden.focused)
		self.assertEqual(self.messages, [])

	def test_the_selected_folder_is_focused(self):
		listId = "class Window::FiltersMenu.class Window::`anonymous namespace'::TabListLayout"
		folders = [
			_FakeUIA(role=_Role.LISTITEM),
			_FakeUIA(role=_Role.LISTITEM, states={_State.SELECTED}),
		]
		self._window(_FakeUIA(role=_Role.LIST, automationId=listId, children=folders))

		self.module.focusChatFolders()

		self.assertEqual([folder.focused for folder in folders], [False, True])

	def test_the_message_input_is_told_from_the_search_field(self):
		field = ".class Ui::InputField.class Ui::InputField::Inner"
		search = _FakeUIA(role=_Role.EDITABLETEXT, automationId=f"class Dialogs::Widget{field}")
		for view in ("HistoryWidget", "HistoryView::ChatWidget.class Ui::RpWidget"):
			with self.subTest(view=view):
				composer = _FakeUIA(role=_Role.EDITABLETEXT, automationId=f"class {view}{field}")
				self._window(search, composer)

				self.module.focusMessageInput()

				self.assertTrue(composer.focused)
				self.assertFalse(search.focused)

	def test_missing_places_are_reported(self):
		self._window()

		self.module.focusMessageList()
		self.module.focusChatFolders()
		self.module.focusMessageInput()
		self.module.changePlaybackSpeed()
		self.module.closePlayer()

		self.assertEqual(
			self.messages,
			[
				"Message list not found",
				"Chat folder list not found",
				"Message input field not found",
				"Nothing is playing right now",
				"Nothing is playing right now",
			],
		)

	def test_the_speed_is_changed_and_focus_put_back_silently(self):
		focus = _messageRow("hi")
		button = _FakeUIA(
			role=_Role.BUTTON,
			name="Playback speed: 1.5x",
			automationId=f"{_PLAYER_ID}.class Ui::RpWidget.class Media::Player::SpeedButton",
		)
		self._window(button)
		self.module._testApi.focusObject = focus

		self.module.changePlaybackSpeed()

		self.assertEqual(button.actionCount, 1)
		self.assertTrue(focus.focused)
		self.assertEqual(self.messages, ["Playback speed: 1.5x"])
		self.assertTrue(self.module.silencesFocus(button))
		self.assertTrue(self.module.silencesFocus(focus))
		self.assertTrue(self.module.silencesFocus(_FakeUIA(), entered=True))
		self.assertFalse(self.module.silencesFocus(_FakeUIA()))
		self.module._quietPress = self.module._quietPress._replace(until=0)
		self.assertFalse(self.module.silencesFocus(focus))

	def test_the_rightmost_of_the_players_buttons_closes_it(self):
		buttons = [
			_FakeUIA(
				role=_Role.BUTTON,
				automationId=f"{_PLAYER_ID}.class Ui::IconButton",
				rectangle=(left, 0, 30, 30),
			)
			for left in (40, 900, 10)
		]
		self._window(*buttons)

		self.module.closePlayer()

		self.assertEqual([button.actionCount for button in buttons], [0, 1, 0])
		self.assertEqual(self.messages, ["The audio player has been closed"])


class TelegramMenuCommandTests(unittest.TestCase):
	def setUp(self):
		self.module = _loadTelegramModule()
		self.module._testApi.foregroundObject = _FakeUIA(className="MainWindow")
		self.module._testApi.focusObject = _sentMessage()
		self.sent = self.module._testKeyboard.sent
		self.messages = self.module._testUi.messages
		self.module._testClient.root = _FakeUIA()

	def _openMenu(self, *names):
		items = [_FakeUIA(role=_Role.MENUITEM, name=name) for name in names]
		menu = _FakeUIA(role=_Role.MENU, children=items)
		foreign = _FakeUIA(role=_Role.MENU, children=[_FakeUIA(role=_Role.MENUITEM, name="Reply")])
		foreign.processID = 2
		self.module._testClient.root = _FakeUIA(children=[foreign, menu])
		return items

	def _runTimers(self, limit=100):
		calls = self.module._testCore.calls
		while calls and limit:
			limit -= 1
			function, args = calls.pop(0)
			function(*args)
		self.assertEqual(calls, [])

	def test_reply_and_edit_are_chosen_from_the_menu(self):
		for command, names, index in (
			(self.module.replyToMessage, ("Reply", "Pin", "Edit"), 0),
			(self.module.editMessage, ("Reply", "Pin", "Edit"), 2),
			(self.module.replyToMessage, ("\u200eرد", "تحرير"), 0),
			(self.module.editMessage, ("回覆", "編輯\tCtrl+E"), 1),
		):
			with self.subTest(names=names, index=index):
				self.sent.clear()
				items = self._openMenu(*names)

				self.assertTrue(command())
				self.assertTrue(self.module.silencesFocus(items[0]))
				self._runTimers()

				self.assertEqual(
					[item.actionCount for item in items], [int(i == index) for i in range(len(items))]
				)
				self.assertEqual(self.sent, ["applications"])
				self.assertFalse(self.module.silencesFocus(items[0]))
		self.assertEqual(self.messages, [])

	def _chat(self, cells, *commands, saves=("Download Selected",), selectable=True):
		"""Focus a message with these cells, in a Telegram that takes the keys sent to it.

		Commands are in the menu of the message, and saves in that of the selection.
		"""
		module = self.module
		module._testClient.root = _FakeUIA()
		module._rowCells = lambda message: dict(cells)
		module.winUser.getKeyState = lambda key: 0
		focus = _FakeUIA(role=_Role.LISTITEM, automationId=_CHAT_VIEW_LIST_ID)
		self.list = _FakeUIA(role=_Role.LIST, automationId=_CHAT_VIEW_LIST_ID, children=[focus])
		module._testApi.focusObject = focus
		self.items = {}

		def send(name):
			self.sent.append(name)
			if name == "applications":
				names = ("Delete Selected", *saves) if _State.SELECTED in focus.states else ("Reply", *commands)
				self.items.update(zip(names, self._openMenu(*names)))
			elif name == "escape":
				module._testClient.root = _FakeUIA()
			elif name == "control+space" and selectable:
				focus.states ^= {_State.SELECTED}

		module.KeyboardInputGesture = types.SimpleNamespace(
			fromName=lambda name: types.SimpleNamespace(send=lambda: send(name)),
		)
		return focus

	def _pressed(self):
		return [name for name, item in self.items.items() if item.actionCount]

	def test_a_file_or_photo_is_saved_through_the_selection(self):
		for cells, command in (
			({"download": "Ready", "filename": "a.pdf"}, "Download Selected"),
			({"media_type": "Photo", "dimensions": "800x600"}, "Save Selected"),
		):
			with self.subTest(cells=cells):
				self.sent.clear()
				self.messages.clear()
				self._chat(cells, saves=(command,))
				self.assertTrue(self.module.saveMessageFile())
				self._runTimers()
				self.assertEqual(self.sent, ["control+space", "applications"])
				self.assertEqual(self._pressed(), [command])
				self.assertEqual(self.messages, ["Downloading"])
				self.assertIsNone(self.module._menuCommand)

	def test_messages_selected_by_the_user_are_saved_together(self):
		self._chat({"download": "Ready"}).states.add(_State.SELECTED)
		self.assertTrue(self.module.saveMessageFile())
		self._runTimers()
		self.assertEqual(self.sent, ["applications"])
		self.assertEqual(self._pressed(), ["Download Selected"])

	def test_a_message_that_cannot_be_saved_is_not_left_selected(self):
		focus = self._chat({"download": "Ready"}, saves=())
		self.module.saveMessageFile()
		self._runTimers()
		self.assertEqual(self.sent, ["control+space", "applications", "escape", "control+space"])
		self.assertNotIn(_State.SELECTED, focus.states)
		self.assertEqual(self._pressed(), [])
		self.assertEqual(self.messages, ["Unable to save the file in this message"])

	def test_nothing_is_opened_when_the_message_cannot_be_selected(self):
		self._chat({"download": "Ready"}, selectable=False)
		self.module.saveMessageFile()
		self._runTimers()
		self.assertEqual(self.sent, ["control+space"])
		self.assertEqual(self.messages, ["Unable to save the file in this message"])
		self.assertIsNone(self.module._menuCommand)

	def test_saving_waits_for_the_keys_of_the_command(self):
		self._chat({"download": "Ready"})
		self.module.winUser.getKeyState = lambda key: 0x8000
		self.module.saveMessageFile()
		# A held key is kept from Telegram, and does not start again.
		self.assertTrue(self.module.saveMessageFile())
		self.assertTrue(self.module.canShowMessageFile())
		self.assertEqual(len(self.module._testCore.calls), 1)
		self.assertEqual(self.sent, [])
		self.module.winUser.getKeyState = lambda key: 0
		self._runTimers()
		self.assertEqual(self._pressed(), ["Download Selected"])

	def test_keys_that_stay_held_end_the_command(self):
		self._chat({"download": "Ready"})
		self.module.winUser.getKeyState = lambda key: 0x8000
		self.module.saveMessageFile()
		self._runTimers()
		self.assertEqual(self.sent, [])
		self.assertIsNone(self.module._menuCommand)

	def test_saving_stops_when_the_user_moves_or_leaves(self):
		for leave in (
			lambda: setattr(self.module._testApi, "focusObject", _sentMessage()),
			lambda: setattr(self.module._testApi, "focusObject", _FakeUIA(role=_Role.EDITABLETEXT)),
			lambda: setattr(self.module._testWinUser, "foregroundProcessID", 2),
		):
			self.module._testWinUser.foregroundProcessID = 1
			self.sent.clear()
			self._chat({"download": "Ready"})
			self.module.winUser.getKeyState = lambda key: 0x8000
			self.module.saveMessageFile()
			leave()
			self.module.winUser.getKeyState = lambda key: 0
			self._runTimers()
			self.assertEqual(self.sent, [])
			self.assertIsNone(self.module._menuCommand)

	def test_space_shows_a_downloaded_file_in_its_folder(self):
		self._chat({"download": "Ready", "filename": "a.pdf"}, "Show in Folder", "Save As...")
		self.assertTrue(self.module.showMessageFile())
		self._runTimers()
		self.assertEqual(self.sent, ["applications"])
		self.assertEqual(self._pressed(), ["Show in Folder"])
		self.assertEqual(self.messages, [])

	def test_space_downloads_a_file_first(self):
		self._chat({"download": "Not downloaded", "filename": "a.pdf"}, "Save As...")
		self.module.showMessageFile()
		self._runTimers()
		self.assertEqual(self.sent, ["applications", "escape", "control+space", "applications"])
		self.assertEqual(self._pressed(), ["Download Selected"])
		self.assertEqual(self.messages, ["Downloading"])
		self.assertIsNone(self.module._menuCommand)

	def test_space_does_not_cancel_a_download(self):
		self._chat({"download": "Downloading", "filename": "a.pdf"}, "Cancel Download")
		self.module.showMessageFile()
		self._runTimers()
		self.assertEqual(self.sent, ["applications", "escape"])
		self.assertEqual(self._pressed(), [])
		self.assertEqual(self.messages, ["Still downloading"])

	def test_space_is_never_sent_to_a_menu_that_stays_open(self):
		self._chat({"download": "Ready", "filename": "a.pdf"}, "Save As...")
		send = self.module.KeyboardInputGesture.fromName

		def fromName(name):
			if name == "escape":
				return types.SimpleNamespace(send=lambda: self.sent.append(name))
			return send(name)

		self.module.KeyboardInputGesture.fromName = fromName
		self.module.showMessageFile()
		self._runTimers()
		self.assertEqual(self.sent, ["applications", "escape"])
		self.assertEqual(self.messages, ["Unable to save the file in this message"])

	def test_a_held_key_saves_once(self):
		self._chat({"download": "Ready"})
		self.module.saveMessageFile()
		self._runTimers()
		self.assertTrue(self.module.saveMessageFile())
		self._runTimers()
		self.assertEqual(self.sent, ["control+space", "applications"])
		self.module._lastFileKey = (None, None, 0.0)
		self.module._testApi.focusObject.states.clear()
		self.module._testClient.root = _FakeUIA()
		self.module.saveMessageFile()
		self._runTimers()
		self.assertEqual(self.sent, ["control+space", "applications"] * 2)

	def test_the_other_key_is_not_taken_for_a_held_one(self):
		self._chat({"download": "Downloading", "filename": "a.pdf"}, "Cancel Download")
		self.module.showMessageFile()
		self._runTimers()
		self.module.saveMessageFile()
		self._runTimers()
		self.assertEqual(self._pressed(), ["Download Selected"])

	def test_no_key_is_sent_when_the_focus_does_not_come_back_from_the_menu(self):
		self._chat({"download": "Ready", "filename": "a.pdf"}, "Save As...")
		send = self.module.KeyboardInputGesture.fromName

		def fromName(name):
			if name == "escape":
				self.module._testApi.focusObject = _FakeUIA(role=_Role.EDITABLETEXT)
			return send(name)

		self.module.KeyboardInputGesture.fromName = fromName
		self.module.showMessageFile()
		self._runTimers()
		self.assertEqual(self.sent, ["applications", "escape"])
		self.assertIsNone(self.module._menuCommand)

	def test_the_selection_is_undone_once_the_focus_is_back(self):
		message = self._chat({"download": "Ready"}, saves=())
		send = self.module.KeyboardInputGesture.fromName

		def fromName(name):
			if name == "escape":
				self.module._testApi.focusObject = _FakeUIA(role=_Role.LIST)
				self.module._testCore.callLater(0, self._giveFocusBack, message, 5)
			return send(name)

		self.module.KeyboardInputGesture.fromName = fromName
		self.module.saveMessageFile()
		self._runTimers()
		self.assertNotIn(_State.SELECTED, message.states)
		self.assertEqual(self.messages, ["Unable to save the file in this message"])
		self.assertIsNone(self.module._menuCommand)

	def _giveFocusBack(self, message, timers):
		if timers:
			self.module._testCore.callLater(0, self._giveFocusBack, message, timers - 1)
		else:
			self.module._testApi.focusObject = message

	def test_a_menu_that_closed_without_a_focus_event_is_no_obstacle(self):
		message = self._chat({"download": "Ready"})
		self.module._testApi.focusObject = _FakeUIA(role=_Role.MENUITEM)
		self.module._saveMessage(message)
		self._runTimers()
		self.assertEqual(self._pressed(), ["Download Selected"])

	def test_typing_is_not_held_back_by_a_command(self):
		self._chat({"download": "Ready"}, selectable=False)
		self.module.saveMessageFile()
		self.assertTrue(self.module.canShowMessageFile())
		self.module._testApi.focusObject = _FakeUIA(role=_Role.EDITABLETEXT)
		self.assertFalse(self.module.canShowMessageFile())
		self.assertFalse(self.module.canSaveMessageFile())

	def test_a_command_that_fails_to_end_gives_the_keys_back(self):
		self._chat({})
		self.module._startMenuCommand()
		self.assertTrue(self.module.canShowMessageFile())
		self.module._menuCommandUntil = 0
		self.assertFalse(self.module.canShowMessageFile())
		self.assertFalse(self.module.canSaveMessageFile())

	def test_the_keys_are_left_to_telegram_without_a_file(self):
		file = {"download": "Ready", "filename": "a.pdf"}
		video = {"download": "Ready", "filename": "a.mp4"}
		for cells, saves, shows in (
			({}, False, False),
			({"media_type": "Call", "duration": "0:10"}, False, False),
			({"media_type": "Photo", "dimensions": "800x600"}, True, False),
			({"download": "Ready", "played": "Played", "duration": "0:10"}, True, False),
			({"download": "Ready", "title": "Song"}, True, False),
			({"download": "Ready", "filename": "a.OPUS"}, True, False),
			(video, True, False),
			({**video, "dimensions": "800x600"}, True, True),
			(file, True, True),
		):
			with self.subTest(cells=cells):
				self._chat(cells)
				self.assertIs(self.module.canSaveMessageFile(), saves)
				self.assertIs(self.module.canShowMessageFile(), shows)
		self._chat(file)
		self.list.children.append(
			_FakeUIA(role=_Role.LISTITEM, automationId=_CHAT_VIEW_LIST_ID, states={_State.SELECTED})
		)
		self.assertFalse(self.module.saveMessageFile())
		self.assertFalse(self.module.showMessageFile())
		self._chat(file).UIAAutomationId = _CLASSIC_HISTORY_LIST_ID
		self.assertTrue(self.module.canSaveMessageFile())
		self.assertFalse(self.module.canShowMessageFile())
		self.module._testApi.focusObject = _FakeUIA(role=_Role.EDITABLETEXT)
		self.assertFalse(self.module.saveMessageFile())
		self.assertFalse(self.module.showMessageFile())
		self.assertEqual(self.sent, [])

	def test_the_menu_is_awaited(self):
		self.module.replyToMessage()
		function, args = self.module._testCore.calls.pop(0)
		function(*args)
		items = self._openMenu("Reply")
		self._runTimers()

		self.assertEqual(items[0].actionCount, 1)

	def test_the_menu_is_closed_without_the_command(self):
		items = self._openMenu("Reply", "Pin")

		self.module.editMessage()
		self._runTimers()

		self.assertEqual([item.actionCount for item in items], [0, 0])
		self.assertEqual(self.sent, ["applications", "escape"])
		self.assertEqual(self.messages, ["Unable to edit this message"])

	def test_the_command_is_dropped_when_the_user_leaves_telegram(self):
		for names in (("Reply",), ("Pin",)):
			with self.subTest(names=names):
				self.sent.clear()
				items = self._openMenu(*names)
				foreignItem = self.module._testClient.root.children[0].children[0]
				self.module._testWinUser.foregroundProcessID = 1
				self.module._testApi.focusObject = _sentMessage()
				self.module.replyToMessage()
				self.module._testWinUser.foregroundProcessID = 2
				self.module._testApi.focusObject = foreignItem
				self._runTimers()

				self.assertEqual([items[0].actionCount, foreignItem.actionCount], [0, 0])
				self.assertEqual(self.sent, ["applications"])
				self.assertIsNone(self.module._menuCommand)
		self.assertEqual(self.messages, [])

	def test_a_menu_is_awaited_between_two_foreground_windows(self):
		items = self._openMenu("Reply")
		self.module.replyToMessage()
		self.module._testWinUser.foregroundProcessID = 0
		self._runTimers()

		self.assertEqual(items[0].actionCount, 1)

	def test_a_menu_that_never_opens_is_reported(self):
		self.module.replyToMessage()
		self._runTimers()

		self.assertEqual(self.sent, ["applications"])
		self.assertEqual(self.messages, ["Unable to reply to this message"])

	def test_backspace_is_left_to_telegram_while_messages_are_selected(self):
		selected = _FakeUIA(role=_Role.LISTITEM, automationId=_CHAT_VIEW_LIST_ID, states={_State.SELECTED})
		focus = _FakeUIA(role=_Role.LISTITEM, automationId=_CHAT_VIEW_LIST_ID)
		_FakeUIA(role=_Role.LIST, automationId=_CHAT_VIEW_LIST_ID, children=[selected, focus])
		for row in (selected, focus):
			self.module._testApi.focusObject = row
			self.assertFalse(self.module.canEditMessage())
			self.assertFalse(self.module.editMessage())
		self.assertEqual(self.sent, [])

	def test_the_keys_are_left_alone_away_from_messages(self):
		self.module._testApi.focusObject = _FakeUIA(role=_Role.EDITABLETEXT)

		self.assertFalse(self.module.replyToMessage())
		self.assertFalse(self.module.editMessage())
		self.assertEqual(self.sent, [])


_WINDOW_BAR = "class Ui::SlideWrap<class Ui::`anonymous namespace'::Bar>"


class NewMessageTests(unittest.TestCase):
	def setUp(self):
		self.module = _loadTelegramModule()
		self.rows = []
		test = self

		class Row:
			CachedControlType = self.module.UIAHandler.UIA_ListItemControlTypeId

			def __init__(self, name):
				self.CachedName = name

			def buildUpdatedCache(self, request):
				return self

		class Walker:
			def GetLastChildElementBuildCache(self, element, request):
				return test.rows[-1] if test.rows else None

			def GetPreviousSiblingElementBuildCache(self, element, request):
				index = test.rows.index(element)
				return test.rows[index - 1] if index else None

		self.Row = Row
		self.module._uiaHandler = lambda: types.SimpleNamespace(
			clientObject=types.SimpleNamespace(
				RawViewWalker=Walker(),
				CreateCacheRequest=lambda: types.SimpleNamespace(AddProperty=lambda propertyId: None),
			),
			baseCacheRequest=None,
		)
		self.module.UIA = lambda UIAElement: UIAElement
		self.module._findMessageList = lambda: "list"
		self.read = []
		self.module._spokenRowName = lambda message, name: name
		self.module._rowCells = lambda message: {}
		self.module._elementLeft = lambda element: None if element in self.hidden else 0.0
		self.hidden = []
		self.module.ui = types.SimpleNamespace(message=self.read.append)

	def _look(self, *names):
		self.rows[:] = [self.Row(name) for name in names]
		self.module._readNewMessages()

	def test_new_messages_are_read_without_knowing_their_number(self):
		chat = ["Bob\nOne", "Seen\nMe\nTwo", "Bob\nThree"]
		self._look(*chat)
		self._look(*chat)
		self._look("Bob\nZero", *chat)
		self._look(*chat, "Not seen\nMe\nFour", "Bob\nFive")
		self._look(*chat, "Seen\nMe\nFour", "Bob\nFive")
		self.assertEqual(self.read, ["Bob\nFive"])

	def test_the_same_text_again_is_a_new_message(self):
		self._look("Bob\nHi", "Bob\nOk")
		self._look("Bob\nHi", "Bob\nOk", "Bob\nOk")
		self._look("Bob\nHi", "Bob\nOk", "Bob\nOk", "Ann\nOk")
		self.assertEqual(self.read, ["Bob\nOk", "Ann\nOk"])

	def test_a_message_is_read_although_another_was_deleted(self):
		chat = [f"Bob\n{number}" for number in range(20)]
		self._look(*chat)
		del chat[-2]
		self._look(*chat, "Bob\nNew")
		self.assertEqual(self.read, ["Bob\nNew"])

	def _useCells(self):
		"""Give the messages cells: their sender, text and time, and whether they are edited."""

		def cells(message):
			sender, text, time, *rest = message.CachedName.split("\n")
			found = {"sender": sender, "message": text, "time": time}
			return {**found, "edited": "edited"} if "edited" in rest else found

		self.module._messageObject = lambda row: row
		self.module._rowCells = cells

	def test_a_message_is_read_although_the_last_one_was_deleted(self):
		self._useCells()
		self._look("Bob\nOne\n10:00", "Bob\nTwo\n10:00")
		self._look("Bob\nOne\n10:00", "Bob\nThree\n10:00")
		self._look("Bob\nOne\n10:00", "Bob\nTwo\n10:00", "Ann\nTwo\n10:00")
		self.assertEqual(self.read, ["Bob\nThree\n10:00", "Bob\nTwo\n10:00", "Ann\nTwo\n10:00"])

	def test_a_message_that_changes_is_not_read_again(self):
		self._useCells()
		first = "Ann\nHi\n9:00"
		self._look(first, "Bob\nOne\n10:00")
		self._look(first, "Bob\nOne\n10:00\nReactions: x")
		self._look(first, "Bob\nOne and more\n10:00")
		self._look(first, "Bob\nOther\n10:00\nedited")
		self.assertEqual(self.read, [])
		self._look(first, "Bob\nOther\n10:00\nedited\nReactions: x", "Bob\nNew\n10:00")
		self.assertEqual(self.read, ["Bob\nNew\n10:00"])

	def test_a_message_is_read_although_the_one_before_it_changed(self):
		self._useCells()
		for new in ("Bob\nOK thanks\n10:00", "Bob\nOK\n10:00"):
			with self.subTest(new=new):
				self.read.clear()
				self.module._watchedMessages = None
				self._look("Ann\nHi\n9:00", "Bob\nOK\n10:00")
				self._look("Ann\nHi\n9:00", "Bob\nOK\n10:00\nReactions: x", new)
				self.assertEqual(self.read, [new])

	def test_history_loaded_at_the_start_is_not_read(self):
		self._useCells()
		chat = ["Ann\nHi\n9:00", "Bob\nOK\n10:00"]
		self._look(*chat)
		self._look("Ann\nHi\n8:00", "Bob\nOK\n8:01", *chat)
		self.assertEqual(self.read, [])

	def test_the_chat_of_the_window_in_front_is_watched(self):
		windows = {"first": "list", "second": "other list", "call": None}
		front = "first"
		self.module._foregroundObject = lambda: front
		self.module._findMessageList = lambda: windows[front]
		self.module._sameUIAElement = lambda left, right: left == right
		self._look("Bob\nOne")
		front = "second"
		self._look("Bob\nOne", "Ann\nTwo")
		self.assertEqual(self.read, [])
		front = "call"
		self._look("Bob\nOne", "Ann\nTwo", "Ann\nThree")
		self.assertEqual(self.read, [])

	def test_the_first_message_of_an_empty_chat_is_read(self):
		for _step in range(3):
			self._look()
		self._look("Bob\nOne")
		self.assertEqual(self.read, ["Bob\nOne"])

	def test_a_chat_that_was_loading_is_not_read(self):
		self._look()
		self._look("Bob\nOne", "Bob\nTwo")
		self.assertEqual(self.read, [])

	def test_a_hidden_chat_is_not_read(self):
		self._look("Bob\nOne")
		self.hidden.append(self.module._watchedMessages.messageList)
		with self.assertRaises(LookupError):
			self._look("Bob\nOne", "Bob\nTwo")
		self.assertIsNone(self.module._watchedMessages)
		self.assertEqual(self.read, [])

	def test_a_window_without_a_chat_is_searched_again_only_after_the_focus_moves(self):
		searches = []
		self.module._findMessageList = lambda: searches.append(1)
		focus = "chat list"
		self.module._focusObject = lambda: focus
		for _step in range(9):
			self._look()
		self.assertEqual(len(searches), 3)
		focus = "message"
		self._look()
		self.assertEqual(len(searches), 4)

	def _useDelivery(self):
		"""Give the messages cells, and count the sounds. A message is a dict here, kept between looks."""
		self.sounds = []
		self.module._playSentSound = lambda: self.sounds.append(1)
		self.module._messageObject = lambda row: row

		def cells(row):
			if row not in self.rows:
				raise RuntimeError("the message is gone")
			seen, sender, text, delivery = row.CachedName.split("\n")
			found = {"sender": sender, "message": text, "delivery": delivery, "time": "at 10:00"}
			return {**found, "seen": seen} if seen else found

		self.module._rowCells = cells
		self.module._learnedSentTexts.add("Verzonden")

	def _add(self, text, delivery, seen="Ongezien"):
		# "Ongezien" is in no table, so nothing here depends on Telegram's language.
		row = self.Row(f"{seen}\nIk\n{text}\n{delivery}")
		self.rows.append(row)
		return row

	def _sounds(self):
		self.module._readNewMessages()
		count = len(self.sounds)
		self.sounds.clear()
		return count

	def test_a_sound_tells_that_a_message_is_sent(self):
		self._useDelivery()
		self._add("One", "Verzonden")
		self.assertEqual(self._sounds(), 0)
		self._add("Two", "Verzonden")
		self.assertEqual(self._sounds(), 1)
		self.assertEqual(self._sounds(), 0)
		self._add("From Bob", "Ontvangen", seen="")
		self.assertEqual(self._sounds(), 0)

	def test_the_sound_waits_until_the_message_is_sent(self):
		self._useDelivery()
		self._add("One", "Verzonden")
		self._sounds()
		first, second = self._add("Two", "Verzenden"), self._add("Three", "Verzenden")
		self.assertEqual([self._sounds(), self._sounds()], [0, 0])
		for row in (first, second):
			row.CachedName = row.CachedName.replace("Verzenden", "Verzonden")
			self.assertEqual([self._sounds(), self._sounds()], [1, 0])
		self.assertEqual(self.module._watchedMessages.sending, ())

	def test_a_message_that_fails_or_is_deleted_has_no_sound(self):
		self._useDelivery()
		self._add("One", "Verzonden")
		self._sounds()
		row = self._add("Two", "Verzenden")
		self.assertEqual(self._sounds(), 0)
		row.CachedName = row.CachedName.replace("Verzenden", "Mislukt")
		self.assertEqual(self._sounds(), 0)
		self.rows.remove(row)
		self.assertEqual(self._sounds(), 0)
		self.assertEqual(self.module._watchedMessages.sending, ())

	def test_sent_is_learned_from_a_message_that_was_read(self):
		module = _loadTelegramModule()
		for seen, delivery in (("Ongezien", "Verzenden"), ("Gezien", "Verzonden")):
			cells = [
				_FakeUIA(automationId="seen", name=seen, description="Gezien"),
				_FakeUIA(automationId="delivery", name=delivery),
			]
			module._rowCells(_FakeUIA(role=_Role.LISTITEM, children=cells))
		self.assertEqual(module._learnedSentTexts, {"Verzonden"})

	def test_earlier_messages_that_wait_or_failed_are_not_taken_for_sent(self):
		self._useDelivery()
		for number in range(3):
			self._add(f"Old {number}", "Verzenden")
		self._sounds()
		row = self._add("New", "Verzenden")
		self.assertEqual(self._sounds(), 0)
		row.CachedName = row.CachedName.replace("Verzenden", "Verzonden")
		self.assertEqual(self._sounds(), 1)

	def test_a_message_sounds_at_once_until_sent_is_known(self):
		self._useDelivery()
		self.module._learnedSentTexts.clear()
		self._add("From Bob", "Ontvangen", seen="")
		self._sounds()
		self._add("One", "Verzenden")
		self.assertEqual([self._sounds(), self._sounds()], [1, 0])

	def test_messages_in_saved_messages_sound_and_are_not_read(self):
		saved = "Opgeslagen berichten"
		self._useDelivery()
		messageCells = self.module._rowCells
		self.module._rowCells = lambda row: row if isinstance(row, dict) else messageCells(row)
		self.module._findTelegramChatList = lambda window: window
		self.module._chatRowsWith = lambda chatList, text: chatList
		mine = [{"type": saved, "name": "Ann"}, {"type": "Groep", "name": "Friends"}]
		# The title of the window, the chat list of each window, the sender, and whether it sounds.
		for title, windows, sender, isSaved in (
			(f"(3) {saved} \u2013 (12)", [mine], "Ann", True),
			# Remembered in a window of its own, with the main window closed.
			(f"{saved} @ Ann", [None], "Ann", True),
			# A group with that name.
			(saved, [mine], "Bob", False),
			("Friends", [mine], "Ann", False),
			# A group named like the type of the others.
			("Groep", [mine], "Bob", False),
			("Groep", [mine], "Groep", False),
			# Its member is named like another group.
			("Groep", [[*mine, {"type": "Groep", "name": "Groep"}]], "Friends", False),
		):
			with self.subTest(title=title, sender=sender):
				self.module._telegramWindows = lambda windows=windows: windows
				self._checkSaved(title, sender, isSaved)
		# The user's own messages have a read state in any other chat.
		self.module._watchedMessages = None
		self.module._telegramWindows = lambda: [mine]
		self.module._windowTitle = lambda: "Groep"
		self.rows.clear()
		self.read.clear()
		self._add("One", "Verzonden")
		self._sounds()
		self.rows.append(self.Row("\nFriends\nTwo\nOntvangen"))
		self.assertEqual((self._sounds(), len(self.read)), (0, 1))
		# The chat has a window of its own and has not been found before.
		self.module._learnedSavedMessages.clear()
		self.module._telegramWindows = lambda: [None, mine]
		self._checkSaved(saved, "Ann", True)

	def _checkSaved(self, title, sender, isSaved):
		self.module._windowTitle = lambda: title
		self.module._watchedMessages = None
		self.rows.clear()
		self.read.clear()
		for text in ("One", "Two"):
			self.rows.append(self.Row(f"\n{sender}\n{text}\nOntvangen"))
			sounds = self._sounds()
		self.assertEqual((sounds, len(self.read)), (1, 0) if isSaved else (0, 1))

	def test_the_chat_list_is_searched_by_the_type(self):
		def chat(chatType, name):
			cells = [_FakeUIA(automationId="type", name=chatType), _FakeUIA(automationId="name", name=name)]
			return _FakeUIA(role=_Role.LISTITEM, name=f"{chatType}, {name}, Hi", children=cells)

		module = _loadTelegramModule()
		rows = [chat("Groep", "Groep"), chat("Groep", "Friends"), chat("Kanaal", "Groep, news")]
		module._telegramWindows = lambda: ("own window", "main window")
		chatList = _FakeUIA(role=_Role.LIST, children=rows)
		module._findTelegramChatList = lambda window: chatList if window == "main window" else None
		module.UIA = lambda UIAElement: UIAElement
		for row in rows:
			row.buildUpdatedCache = lambda request, row=row: row
		self.assertEqual(module._namesOfChatsOfType("Groep"), {"Groep", "Friends"})

	def test_reading_and_the_sound_are_separate_settings(self):
		for setting, expected in (("readNewMessages", ([], 1)), ("playSentSound", (["Bob"], 0))):
			with self.subTest(off=setting):
				self._useDelivery()
				self.rows.clear()
				self.read.clear()
				self.module._watchedMessages = None
				self.module._SETTING_DEFAULTS.update(readNewMessages=True, playSentSound=True)
				self.module._SETTING_DEFAULTS[setting] = False
				self.module._spokenRowName = lambda message, name: "Bob"
				self._add("One", "Verzonden")
				self._sounds()
				self._add("Two", "Verzonden")
				self._add("From Bob", "Ontvangen", seen="")
				sounds = self._sounds()
				self.assertEqual((self.read, sounds), expected)

	def test_the_sound_file_is_played(self):
		played = []
		sys.modules["nvwave"] = types.SimpleNamespace(playWaveFile=played.append)
		self.addCleanup(sys.modules.pop, "nvwave")
		self.module._playSentSound()
		self.assertTrue(Path(played[0]).is_file())

	def test_a_message_that_changes_is_not_new(self):
		self._look("Bob\nOne", "Bob\nFile, Downloading")
		self._look("Bob\nOne", "Bob\nFile, Ready")
		self.assertEqual(self.read, [])


class VersionInformationTests(unittest.TestCase):
	def setUp(self):
		self.module = _loadTelegramModule()
		self.shown = []
		self.module._showTextWindow = lambda title, text: self.shown.append((title, text))

	def _window(self, *bars, version="7.5.4.0", className="class MainWindow"):
		body = _FakeUIA(className="class Ui::RpWidget", children=list(bars))
		window = _FakeUIA(className=className, children=[body])
		window.appModule = types.SimpleNamespace(appName="telegram", productVersion=version)
		return window

	def _bar(self, *children):
		return _FakeUIA(className=_WINDOW_BAR, children=[_FakeUIA(children=list(children))])

	def test_the_bar_tells_that_screen_reader_mode_is_active(self):
		self.module._testApi.foregroundObject = self._window(self._bar())
		self.assertIs(self.module.screenReaderModeActive(), True)

	def test_a_window_without_the_bar_is_not_in_screen_reader_mode(self):
		self.module._testApi.foregroundObject = self._window()
		self.assertIs(self.module.screenReaderModeActive(), False)

	def test_the_outdated_system_bar_is_not_the_screen_reader_bar(self):
		outdated = self._bar(_FakeUIA(role=_Role.BUTTON, className="class Ui::IconButton"))
		self.module._testApi.foregroundObject = self._window(outdated)
		self.assertIs(self.module.screenReaderModeActive(), False)
		self.module._testApi.foregroundObject = self._window(outdated, self._bar())
		self.assertIs(self.module.screenReaderModeActive(), True)

	def test_the_main_window_is_read_behind_another_telegram_window(self):
		self.module._testApi.foregroundObject = self._window(className="class Calls::Window")
		self.module._testApi.desktopObject.children = [self._window(self._bar())]
		self.assertIs(self.module.screenReaderModeActive(), True)

	def test_an_unreadable_window_is_not_reported_as_disabled(self):
		window = self._window(self._bar())
		window.failQuery = True
		for foreground in (None, window, self._window(className="class Calls::Window")):
			self.module._testApi.foregroundObject = foreground
			self.assertIsNone(self.module.screenReaderModeActive())

	def test_a_failed_query_inside_a_readable_window_is_not_a_state(self):
		outdated = self._bar(_FakeUIA(role=_Role.BUTTON, className="class Ui::IconButton"))
		window = self._window(outdated)
		self.module._testApi.foregroundObject = window
		for failing in (window.children[0], outdated):
			with self.subTest(failing=failing.UIAClassName):
				failing.failQuery = True
				self.assertIsNone(self.module.screenReaderModeActive())
				failing.failQuery = False

	def test_versions_and_mode_are_shown_in_one_window(self):
		for bars, mode in (((self._bar(),), "enabled"), ((), "disabled")):
			self.module._testApi.foregroundObject = self._window(*bars)
			self.module.showVersions("The add-on", "0.1.5")
			self.assertEqual(
				self.shown.pop(),
				(
					"The add-on",
					"Telegram Desktop version: 7.5.4.0.\nAdd-on version: 0.1.5.\n"
					f"Telegram's screen reader mode: {mode}.",
				),
			)

	def test_missing_information_is_shown_as_such(self):
		self.module.showVersions("The add-on", "")
		self.assertEqual(
			self.shown[0][1],
			"Telegram Desktop version: -.\nAdd-on version: -.\nTelegram's screen reader mode: unknown.",
		)

	def test_the_information_is_spoken_when_the_window_cannot_open(self):
		def fail(title, text):
			raise RuntimeError("no window")

		self.module._showTextWindow = fail
		self.module.log.exception = lambda *args, **kwargs: None
		self.module._testApi.foregroundObject = self._window()
		self.module.showVersions("The add-on", "0.1.5")
		self.assertIn("Add-on version: 0.1.5.", self.module._testUi.messages[0])


if __name__ == "__main__":
	unittest.main()
