# A part of Telegram Desktop Accessibility for NVDA
# Copyright (C) 2026 Ken Chang
# This file is covered by the GNU General Public License.
# See the file COPYING.txt for more details.

"""Telegram's controls over AT-SPI, for Linda, the port of NVDA to Linux.

``telegram.py`` puts these functions in place of its own of the same names when
there is no UI Automation. An "element" is an NVDA object here.

On Linux Telegram does not give the C++ class names it gives on Windows: almost
every control is a ``Ui::RpWidget``. Controls are told apart by role, state and
place in the tree instead, which do not depend on Telegram's display language.
"""

from __future__ import annotations

from collections.abc import Callable, Iterator
import os
import re
from typing import Any

import api
import core
from keyboardHandler import KeyboardInputGesture
from linuxPlatform.files import startfile as _startFile  # noqa: F401 # pyright: ignore[reportUnusedImport]
from logHandler import log
import winUser


_MAX_NODES = 2000
_MAX_PARENT_STEPS = 16
_PRESS_POLL_MS = 20
# Two seconds, as the keys of the command itself have to be released first.
_PRESS_POLLS = 100
# Telegram gets 200 ms to take a key before the focus may move on.
_KEY_POLLS = 10
_MODIFIER_KEYS = (
	winUser.VK_SHIFT,
	winUser.VK_CONTROL,
	winUser.VK_MENU,
	winUser.VK_LWIN,
	winUser.VK_RWIN,
)
# The speed button's name ends in the speed, such as "1.5x", in every language.
_SPEED = re.compile(r"\d(?:[.,]\d+)?x\b")
# Telegram's log starts with this line, as "Launched version: 7002010" for 7.2.10.
_LAUNCHED_VERSION = re.compile(rb"Launched version: (\d+)")
_LOG_START_BYTES = 4096
# Buttons of one row can differ by a pixel or two when the display is scaled.
_ROW_TOLERANCE = 4

# A window is in front within some milliseconds, unless the window manager refuses.
_WINDOW_POLLS = 50

# The button being pressed. Telegram has to focus it, which is not to be announced.
_pressedButton: Any | None = None
# Stands for the last command that presses a button. A newer one takes over from it.
_lastPress: object | None = None
# The window to go back to, while another one is only in front to press a button of its own.
_returnWindow: Any | None = None


def _atspiRole(obj: Any) -> str:
	try:
		return obj.atspiRole
	except Exception:
		return ""


def _atspiStates(obj: Any) -> frozenset[str]:
	try:
		return obj.atspiStates
	except Exception:
		return frozenset()


def _children(obj: Any) -> list[Any]:
	try:
		return list(obj.children)
	except Exception:
		return []


def _ancestors(obj: Any) -> Iterator[Any]:
	for _step in range(_MAX_PARENT_STEPS):
		try:
			obj = obj.parent
		except Exception:
			return
		if not _atspiRole(obj):
			return
		yield obj


def _isShowing(obj: Any) -> bool:
	return "showing" in _atspiStates(obj)


def _walk(root: Any, *, hidden: bool = False) -> Iterator[Any]:
	"""Yield root and what is below it, in tree order, without the rows of lists.

	Unlike UI Automation, AT-SPI also has the controls that Telegram hides.
	"""
	pending = [root]
	for _visited in range(_MAX_NODES):
		if not pending:
			return
		obj = pending.pop()
		if not hidden and obj is not root and not _isShowing(obj):
			continue
		yield obj
		if _atspiRole(obj) != "list":
			pending.extend(reversed(_children(obj)))


def _isMessageList(obj: Any) -> bool:
	# The only list of Telegram's where several rows can be selected.
	return _atspiRole(obj) == "list" and "multiselectable" in _atspiStates(obj)


def _isFolderList(obj: Any) -> bool:
	# The only list of Telegram's that offers its selection.
	try:
		return _atspiRole(obj) == "list" and "Selection" in obj.atspiInterfaces
	except Exception:
		return False


def _isChatList(obj: Any) -> bool:
	return _atspiRole(obj) == "list" and not _isMessageList(obj) and not _isFolderList(obj)


def _isRowOf(obj: Any, isList: Callable[[Any], bool]) -> bool:
	if _atspiRole(obj) != "list item":
		return False
	return isList(next(_ancestors(obj), None))


def _isMessageRow(obj: Any) -> bool:
	return _isRowOf(obj, _isMessageList)


isTelegramMessage = _isMessageRow


def _isChatRow(obj: Any) -> bool:
	return _isRowOf(obj, _isChatList)


def _isNamedList(obj: Any) -> bool:
	return _isMessageList(obj) or _isChatList(obj)


def _uiaElement(obj: Any) -> Any | None:
	return obj if _atspiRole(obj) else None


def _sameUIAElement(left: Any, right: Any) -> bool:
	return left is not None and right is not None and left == right


def _elementName(element: Any) -> str:
	try:
		return element.name or ""
	except Exception:
		return ""


def _currentName(element: Any) -> str:
	try:
		return element.atspiName or ""
	except Exception:
		return ""


def _providerName(obj: Any) -> str:
	# Only the rows are read differently. NVDA's own name for anything else can
	# say more than the one Telegram gives, and is left alone.
	return _currentName(obj) if _atspiRole(obj) == "list item" else ""


def _cellTexts(obj: Any) -> Iterator[tuple[str, str, str]]:
	for cell in _children(obj):
		identifier = cell.accessibleId
		# Before 7.5.4 the cells have no identifiers, and Qt gives a path of class names.
		if "." in identifier or ":" in identifier:
			identifier = ""
		yield identifier, cell.atspiName, cell.description or ""


def _mainMenuCover(menu: Any) -> tuple[Any, Any] | None:
	"""Return the profile picture and the accounts button at the top of the main menu.

	Neither has a name. The accounts button is as wide as the menu, and the
	picture is above it on the left.
	"""
	buttons = [
		child
		for child in _children(menu)
		if _atspiRole(child) == "button" and _isShowing(child) and not _currentName(child)
	]
	if len(buttons) < 2:
		return None
	area = menu.location
	accounts = next(
		(
			button
			for button in buttons
			if (button.location.left, button.location.width) == (area.left, area.width)
		),
		None,
	)
	if accounts is None:
		return None
	for button in buttons:
		location = button.location
		if location.top < accounts.location.top and location.left + location.width <= (
			area.left + area.width / 2
		):
			return button, accounts
	return None


def _isSuggestion(obj: Any) -> bool:
	"""Return whether obj is the bar with a suggestion above the chats.

	It is a button without a name, with the one that dismisses it inside.
	"""
	if (
		_atspiRole(obj) != "button"
		or _currentName(obj)
		or not any(_atspiRole(child) == "button" for child in _children(obj))
	):
		return False
	for ancestor in _ancestors(obj):
		nearest = next((child for child in _walk(ancestor) if _atspiRole(child) == "list"), None)
		if nearest is not None:
			return _isChatList(nearest)
	return False


def _automationId(obj: Any) -> str:
	"""Return the classes that Windows gives, for the controls without a name that can be told apart."""
	role = _atspiRole(obj)
	if role not in ("button", "filler", "panel") or _currentName(obj):
		return ""
	try:
		if role != "button":
			return "Window::MainMenu" if _mainMenuCover(obj) is not None else ""
		parent = next(_ancestors(obj), None)
		if _isSuggestion(obj):
			return "Dialogs::TopBarSuggestionContent"
		if _isSuggestion(parent):
			return "Dialogs::TopBarSuggestionContent.Ui::IconButton"
		cover = _mainMenuCover(parent)
	except Exception:
		log.debugWarning("Telegram control could not be identified", exc_info=True)
		return ""
	if cover is None:
		return ""
	picture, accounts = cover
	if obj == picture:
		return "Window::MainMenu.Ui::UserpicButton"
	return "Window::MainMenu.Window::MainMenu::ToggleAccountsButton" if obj == accounts else ""


def _windowTitle() -> str:
	return _elementName(api.getForegroundObject())


def _foregroundProcessID() -> int:
	return getattr(api.getForegroundObject(), "processID", None) or 0


def _setElementFocus(element: Any) -> bool:
	# Outside its screen reader mode Telegram makes nothing focusable, and
	# takes the request without doing anything.
	if "focusable" not in _atspiStates(element):
		return False
	element.setFocus()
	return True


def _isInForegroundWindow(element: Any) -> bool:
	foreground = api.getForegroundObject()
	return any(ancestor == foreground for ancestor in _ancestors(element))


def _pressTakesFocus(obj: Any) -> bool:
	"""Return whether obj has the focus only for a command to press it."""
	return _returnWindow is not None or _sameUIAElement(obj, _pressedButton)


def _windowOf(element: Any) -> Any | None:
	windows = api.getDesktopObject().children
	return next((ancestor for ancestor in _ancestors(element) if ancestor in windows), None)


def _activateWindow(window: Any) -> bool:
	"""Ask the window manager to bring another window of the application in front to the front.

	Qt does not do that over AT-SPI. A task bar asks in the same way. It works
	under X11 only, as Wayland lets no program choose the window in front.
	"""
	title = _currentName(window)
	try:
		from Xlib import X, Xatom, display
		from Xlib.protocol import event

		connection = display.Display()
	except Exception:
		log.debugWarning("There is no X server to ask for a Telegram window", exc_info=True)
		return False
	try:
		root = connection.screen().root
		activate = connection.intern_atom("_NET_ACTIVE_WINDOW")

		def read(owner: Any, name: str, kind: int) -> Any:
			value = owner.get_full_property(connection.intern_atom(name), kind)
			return value.value if value is not None else b""

		active = connection.create_resource_object(
			"window", read(root, "_NET_ACTIVE_WINDOW", Xatom.WINDOW)[0]
		)
		application = active.get_wm_class()
		candidates = [
			candidate
			for windowId in read(root, "_NET_CLIENT_LIST", Xatom.WINDOW)
			if windowId != active.id
			and application
			and (candidate := connection.create_resource_object("window", windowId)).get_wm_class()
			== application
			and read(candidate, "_NET_WM_NAME", connection.intern_atom("UTF8_STRING"))
			== title.encode("utf-8")
		]
		# A call has the name of the other person as its title, and so has a chat
		# with them in a window of its own. Neither is taken for the other.
		if len(candidates) == 1:
			# 2 stands for a request of the user's own, such as a task bar's.
			request = event.ClientMessage(
				window=candidates[0], client_type=activate, data=(32, [2, X.CurrentTime, 0, 0, 0])
			)
			root.send_event(request, event_mask=X.SubstructureRedirectMask | X.SubstructureNotifyMask)
			connection.flush()
			return True
	except Exception:
		log.debugWarning("Telegram window could not be brought to the front", exc_info=True)
	finally:
		connection.close()
	return False


def _hasLeftButton(button: Any) -> bool:
	"""Return whether the user has moved the focus on from a button that was pressed."""
	return _isShowing(button) and "focused" not in _atspiStates(button)


def _press(element: Any, done: Callable[[bool], None], *, comeBack: bool = False) -> None:
	"""Press a control, and call done with whether that succeeded.

	Telegram's buttons have no press action on Linux, only one to focus them,
	so a button is focused and pressed with Space. Space is not sent before the
	button has the focus, as it would go to another control, nor while a key of
	the command is still held, as Alt+Space opens the window's menu.

	The key and a move of the focus reach Telegram in different ways, so done is
	called some time after the key. It is not called once a newer command presses
	a button, which reports the result instead.

	A window that is not in front is brought there first. With comeBack, the one
	that was in front returns afterwards, and none of this is announced.
	"""
	global _lastPress, _pressedButton, _returnWindow
	if _atspiRole(element) == "menu item":
		try:
			element.doAction(0)
		except Exception:
			log.debugWarning("Telegram menu item could not be pressed", exc_info=True)
			done(False)
			return
		done(True)
		return
	previous = None if _isInForegroundWindow(element) else api.getForegroundObject()
	if not _setElementFocus(element):
		done(False)
		return
	if previous is not None and not _activateWindow(_windowOf(element)):
		done(False)
		return
	# A command given while an earlier one has the window in front returns for both.
	home = (previous or _returnWindow) if comeBack else None
	_pressedButton = element
	_returnWindow = home
	_lastPress = press = object()

	def finish(succeeded: bool) -> None:
		if _lastPress is not press:
			return
		# The user, or the end of the call, can have changed the window by now.
		if home is not None and _isInForegroundWindow(element) and _activateWindow(home):
			awaitHome(succeeded, _WINDOW_POLLS)
		else:
			end(succeeded)

	def awaitHome(succeeded: bool, remaining: int) -> None:
		if _lastPress is not press:
			return
		if remaining > 1 and _isInForegroundWindow(element):
			core.callLater(_PRESS_POLL_MS, awaitHome, succeeded, remaining - 1)
		else:
			end(succeeded)

	def end(succeeded: bool) -> None:
		# NVDA can get the focus event of the button after the key is sent.
		core.callLater(_PRESS_POLL_MS * 5, release)
		if home is not None:
			# A window that comes to the front silences speech.
			core.callLater(_PRESS_POLL_MS * 5, done, succeeded)
		else:
			done(succeeded)

	def release() -> None:
		global _pressedButton, _returnWindow
		if _lastPress is press:
			_pressedButton = None
			_returnWindow = None

	def poll(remaining: int, windowPolls: int) -> None:
		if _lastPress is not press:
			return
		if not _isInForegroundWindow(element):
			if windowPolls > 1 and api.getForegroundObject() == previous:
				core.callLater(_PRESS_POLL_MS, poll, remaining, windowPolls - 1)
			else:
				finish(False)
		elif "focused" in _atspiStates(element) and not any(
			winUser.getKeyState(key) & 0x8000 for key in _MODIFIER_KEYS
		):
			KeyboardInputGesture.fromName("space").send()
			awaitKey(_KEY_POLLS)
		elif remaining > 1:
			# Once its window is in front, the user leaving it ends this.
			core.callLater(_PRESS_POLL_MS, poll, remaining - 1, 0)
		else:
			finish(False)

	def awaitKey(remaining: int) -> None:
		if _lastPress is not press:
			return
		if remaining and _isShowing(element) and "focused" in _atspiStates(element):
			core.callLater(_PRESS_POLL_MS, awaitKey, remaining - 1)
		else:
			# The button is gone, as that of a closed player, or the user has moved on.
			finish(True)

	core.callLater(_PRESS_POLL_MS, poll, _PRESS_POLLS, _WINDOW_POLLS if previous is not None else 0)


def _findTelegramChatList(root: Any) -> Any | None:
	return next((obj for obj in _walk(root) if _isChatList(obj)), None)


def _chatRowsWith(text: str) -> tuple[Any, ...]:
	"""Return the rows of the chat list in the foreground window with this text in their names."""
	chatList = _findTelegramChatList(api.getForegroundObject())
	if chatList is None:
		return ()
	return tuple(row for row in _children(chatList) if text in _currentName(row))


def _findChatListItem(chatList: Any) -> Any | None:
	"""Return the focused chat, or the list, which passes the focus on to its selected or first chat."""
	focus = api.getFocusObject()
	if _isChatRow(focus):
		return focus
	return chatList if chatList.childCount else None


def _findMessageList() -> Any | None:
	return next((obj for obj in _walk(api.getForegroundObject()) if _isMessageList(obj)), None)


def _findChatFolders() -> Any | None:
	return next((obj for obj in _walk(api.getForegroundObject()) if _isFolderList(obj)), None)


def _isSelected(message: Any) -> bool:
	return "selected" in _atspiStates(message)


def _selectedChild(element: Any) -> Any | None:
	if _isFolderList(element):
		# The list passes the focus on to the selected folder itself.
		return None
	return next((child for child in _children(element) if "selected" in _atspiStates(child)), None)


def _lastMessages(messageList: Any, limit: int) -> tuple[tuple[Any, str], ...]:
	if not _isShowing(messageList):
		# Telegram has opened another chat, with a list of its own.
		raise LookupError("The message list is gone")
	count = messageList.childCount
	rows = (messageList.getChild(index) for index in range(max(0, count - limit), count))
	# The mark above the unread messages is a row too.
	return tuple((row, _currentName(row)) for row in rows if _atspiRole(row) == "list item")


def _messageObject(row: Any) -> Any:
	return row


def _messageListOf(message: Any) -> Any | None:
	return next(_ancestors(message), None)


def _findMessageInput() -> Any | None:
	"""Find the text field nearest to the messages, short of the part of the window with the chats."""
	messages = _findMessageList()
	if messages is None:
		return None
	for ancestor in _ancestors(messages):
		field = None
		for obj in _walk(ancestor):
			if _isChatList(obj):
				# The field found could be the one to search for chats.
				return None
			if field is None and "editable" in _atspiStates(obj):
				field = obj
		if field is not None:
			return field
	return None


def _findTelegramMainMenuButtonFromPoints(root: Any) -> None:
	"""The lookup in the tree is enough here."""


def _findTelegramMainMenuButton(root: Any) -> Any | None:
	# The one of the folder side bar or the one above the chats, whichever is shown.
	return next((obj for obj in _walk(root) if _atspiRole(obj) == "push button menu"), None)


def _telegramMainWindow() -> Any | None:
	"""Return the window with the main menu, even when another one of Telegram's is in front."""
	foreground = api.getForegroundObject()
	if _findTelegramMainMenuButton(foreground) is not None:
		return foreground
	processID = _foregroundProcessID()
	return next(
		(
			window
			for window in api.getDesktopObject().children
			if window.processID == processID and _findTelegramMainMenuButton(window) is not None
		),
		foreground,
	)


def _playerSpeedButton() -> Any | None:
	"""Return the player's speed button, even while it is hidden for what is playing."""
	return next(
		(
			obj
			for obj in _walk(api.getForegroundObject(), hidden=True)
			if _atspiRole(obj) == "button" and _SPEED.search(_currentName(obj))
		),
		None,
	)


def _findSpeedButton() -> Any | None:
	button = _playerSpeedButton()
	return button if button is not None and _isShowing(button) else None


def _findPlayerCloseButton() -> Any | None:
	"""Return the rightmost of the buttons that are the player's own.

	The speed button is in a group with the volume and the order, which is in the player.
	"""
	speedButton = _playerSpeedButton()
	if speedButton is None:
		return None
	for ancestor in list(_ancestors(speedButton))[1:4]:
		buttons = [
			(left, child)
			for child in _children(ancestor)
			if _atspiRole(child) == "button"
			and _isShowing(child)
			and (left := _elementLeft(child)) is not None
		]
		if buttons:
			return max(buttons, key=lambda entry: entry[0])[1]
	return None


def _elementLeft(element: Any) -> float | None:
	try:
		location = element.location
		return float(location.left) if location.width > 0 else None
	except Exception:
		return None


def _elementTop(element: Any) -> float | None:
	try:
		return float(element.location.top)
	except Exception:
		return None


def _isDeviceSelectionCorner(element: Any) -> bool:
	return _atspiRole(next(_ancestors(element), None)) == "button"


def _hasDeviceSelectionCorner(element: Any) -> bool:
	return any(_atspiRole(child) == "button" for child in _children(element))


def _visibleCallButtons(root: Any) -> tuple[Any, ...]:
	"""Return the buttons in the bottom row of a call's window.

	The buttons of the title bar have the same role, but are above that row.
	"""
	buttons: list[tuple[float, Any]] = []
	for obj in _walk(root):
		if _atspiRole(obj) in ("list", "push button menu"):
			# The main window, not a call.
			return ()
		if _atspiRole(obj) == "button" and not _isDeviceSelectionCorner(obj):
			top = _elementTop(obj)
			if top is not None:
				buttons.append((top, obj))
	if not buttons:
		return ()
	bottomRow = max(top for top, _button in buttons) - _ROW_TOLERANCE
	return tuple(button for top, button in buttons if top >= bottomRow)


def _openMenuItems(processID: int) -> tuple[Any, ...]:
	"""Return the items of the context menu that has the focus, or nothing while it opens."""
	focus = api.getFocusObject()
	if _atspiRole(focus) != "menu item" or focus.processID != processID:
		return ()
	for ancestor in _ancestors(focus):
		if _atspiRole(ancestor) == "popup menu":
			# As the menu opens, its items do not count as showing yet.
			return tuple(obj for obj in _walk(ancestor, hidden=True) if _atspiRole(obj) == "menu item")
	return ()


def _telegramVersion() -> str:
	"""Return the version from the log Telegram keeps open, or "" if unreadable.

	A Linux program carries no version, and each kind of package keeps it, and
	the log, in another place. The open file is the same for all of them.
	"""
	files = f"/proc/{_foregroundProcessID()}/fd"
	try:
		for name in os.listdir(files):
			path = f"{files}/{name}"
			try:
				if os.path.basename(os.readlink(path)) != "log.txt":
					continue
				with open(path, "rb") as telegramLog:
					match = _LAUNCHED_VERSION.search(telegramLog.read(_LOG_START_BYTES))
			except OSError:
				# Telegram has closed the file since.
				continue
			if match is not None:
				version = int(match[1])
				return f"{version // 1000000}.{version // 1000 % 1000}.{version % 1000}"
	except OSError:
		log.debugWarning("Telegram's open files could not be read", exc_info=True)
	return ""


def screenReaderModeActive() -> bool | None:
	"""Return whether Telegram works in its screen reader mode, or None if unreadable.

	Telegram makes its buttons focusable for exactly as long as the mode is active.
	"""
	button = _findTelegramMainMenuButton(_telegramMainWindow())
	return "focusable" in _atspiStates(button) if button is not None else None
