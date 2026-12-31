# Telegram Desktop Accessibility

* Author: [Ken Chang](https://t.me/Keyang556)
* [Telegram channel](https://t.me/tdesktopnvda)
* [Telegram user group](https://t.me/tdesktopnvda_group)

## Overview

Telegram Desktop Accessibility is an add-on for Telegram Desktop, for NVDA on Windows and for [Linda](https://github.com/getlinda/linda), the port of NVDA to Linux. It adds direct navigation commands and a key to hang up, controls Telegram through its official command line interface, offers three ways to read replies, and fills missing accessible names on known Telegram controls.

## Features

* `Alt+1` moves focus to the selected chat in the chat list, or to the first chat when no chat is selected.
* `Alt+M` opens Telegram's main menu.
* `Alt+2`, `Alt+4` and `Alt+D` move focus to the messages of the open chat, to the selected chat folder in the side bar, and to the message input field.
* `Ctrl+Enter` on a message opens its link, or lists them when the message has several. Only web, e-mail and Telegram links are offered; file paths in a message are never opened. Elsewhere, such as in the message composer, `Ctrl+Enter` reaches Telegram unchanged.
* Replies can be read in three ways, chosen in NVDA's settings: as Telegram reads them, with the whole original message before the reply; like Unigram, with who is replied to and then the reply only; or like LINE MR, with the reply first and then "Original message: " and its text. Like Unigram is the default. Apart from "Original message", Telegram's own wording is kept, so it follows Telegram's display language.
* `Left Arrow` on a reply reads who wrote the original message and all of its text, as in UnigramPlus: "Bob: Meet at 10:30?". It does so whichever way replies are read.
* `Enter` on a message replies to it, and `Backspace` edits it. While messages are selected, `Backspace` still deletes them, as in Telegram.
* New messages in the open chat are read as they arrive, while Telegram is in the foreground. Your own are not. It can be turned off in the add-on's settings.
* A sound tells you that your message in the open chat has been sent, while Telegram is in the foreground. For a large file it plays when the upload is done. In Saved Messages, where Telegram does not tell when a message is sent, it plays as soon as the message appears, and the message is not read. It can be turned off in the add-on's settings.
* `Ctrl+S` on a message saves its file, photo, video or recording, and all of them when the message has several. `Space` on a file downloads it, or shows it in its folder once it is downloaded. Both use Telegram's own menu, and the mouse is not moved. On any other message, while other messages are selected, and everywhere else, both keys reach Telegram unchanged: `Space` still plays and pauses a voice message, music or a round video, and `Ctrl+S` in the message composer is still Telegram's own.
* `Alt+S` switches the playback speed of a voice message and reports the new speed, and `Alt+E` closes the audio player. Focus stays where it is.
* The reading adjustments of UnigramPlus for messages and the chat list are available, each with its own setting. Those that leave something out of the chat list are off by default.
* `Alt+N` declines a call or hangs up, also while the main Telegram window is in front, and reports the action in Telegram's own wording. Since version 7.6, Telegram Desktop has its own shortcuts for the other call functions, so the add-on no longer has any: `Enter` answers, `Ctrl+Shift+I` mutes or unmutes the microphone, and `Ctrl+Shift+O` turns the camera on or off.
* `NVDA+Alt+C` lists commands that control Telegram through its official command line interface: notifications, connection, proxies, themes, chat folders and updates. The add-on guides you through the permission that Telegram asks for the first time.
* `NVDA+Alt+V` opens a read-only window with the versions of Telegram Desktop and this add-on, and whether Telegram's screen reader mode is enabled, as in UnigramPlus. `Escape` closes it.
* Every command is listed in NVDA's Input Gestures dialog under "Telegram Desktop Accessibility", so any default shortcut can be reassigned or removed. Outside Telegram the assigned keystroke reaches the application unchanged.
* Structural main-menu controls such as Profile and Accounts, unnamed composer controls, and the top-bar suggestion receive useful accessible labels. A real name supplied by Telegram is always preserved.
* A foreground-aware fallback keeps the shortcuts and labels available when UnigramPlus or another installed add-on claims Telegram's shared app-module slot. It does not bind the shortcuts outside Telegram.
* Chat and call controls are detected through Telegram's stable UIA class information rather than a translated control name, so the commands do not depend on Telegram's interface language.
* Controls that expose only Telegram's internal C++ class path no longer announce that path. Other names from Telegram are not replaced.

## Usage

Install the add-on, restart NVDA when prompted, and use the add-on shortcuts from the main Telegram window. No configuration is required. Only the commands of `NVDA+Alt+C` need a permission from Telegram, which is explained under [Controlling Telegram From the Add-on](#controlling-telegram-from-the-add-on).

To choose how replies are read, open NVDA menu > Preferences > Settings, choose the "Telegram Desktop Accessibility" category, and pick one of these under "Read replies". For Alice answering Bob's "Meet at 10:30?" with "Sounds good", they read:

| Choice | Reading |
|---|---|
| **Telegram's default (unchanged)** | Alice, In reply to Bob: Meet at 10:30?, Sounds good, Received at 2:55 PM |
| **Like Unigram: the reply only** (default) | Alice, In reply to Bob, Sounds good, Received at 2:55 PM |
| **Like LINE MR: the reply, then the original message** | Alice, In reply to Bob, Sounds good, Original message: Meet at 10:30?, Received at 2:55 PM |

`Left Arrow` does not depend on this setting. Pressing it on a message that is not a reply reports that it is not a reply. Everywhere else, such as in the message composer, `Left Arrow` works as usual.

The same category has these settings:

| Setting | Default | Effect |
|---|---|---|
| **Say the sender's name in** | In all messages | Chooses whether your own messages, received messages, both or neither say their sender. Members of a group are always named. |
| **Say "You" instead of "Me" for your own messages** | On | Replaces Telegram's word for you as the sender. |
| **Omit "Seen" from messages** | On | Leaves out "Seen" on your own messages. "Not seen" is still read, first. |
| **Read the text of a message before its media details** | Off | Reads the caption of a photo, video or file before its type, name and size. |
| **Omit "Received" and "Seen" from the chat list** | Off | Leaves out these two states of the last message. "Not seen", "Sending" and "Failed" are still read. |
| **Speak the type of chat in the chat list** | Before chat name | Reads "Group", "Channel" or "Bot" before or after the chat's name, or not at all. |
| **Announce muted chats in the chat list** | On | Turn it off to leave out "Muted". |
| **Read new messages in the open chat as they arrive** | On | Reads messages from others in the open chat while Telegram is in the foreground. |
| **Play a sound when a message is sent** | On | Plays a sound once your own message in the open chat has been sent. |
| **Omit the names of the chat list and message list when entering them** | Off | Goes straight to the focused chat or message when focus moves into either list. |

If `Alt+1` cannot find a chat list or the list is empty, NVDA reports that condition. If `Alt+M` is unavailable on the current Telegram screen, NVDA reports that the main menu is not available. `Alt+N` reports that you are not in a call when its button is not on screen. A call runs in a window of its own, so `Alt+N` also works while the main Telegram window is in front. Telegram's own shortcuts for calls work only in the window of the call, which Telegram brings to the front for an incoming call.

The other navigation and player commands also report when there is nothing to move to or nothing is playing, and `Enter` and `Backspace` report when the message cannot be replied to or edited. `Alt+4` needs the folders to be shown in the side bar.

`NVDA+Alt+V` reports the screen reader mode of Telegram itself. Telegram turns it on when it detects a screen reader, and shows a bar at the top of its window while it is on. If the window says "disabled" although NVDA is running, the mode was probably disabled in Telegram: open Telegram's Settings > Advanced and turn off "Disable screen reader mode" under "Screen reader". Telegram shows that option only while the mode is disabled. "Unknown" means that Telegram's main window could not be read, for example because it is minimized to the system tray.

On Linux with Linda, the commands are the same, with these differences:

* From another Telegram window, `Alt+N` brings the call's window to the front for a moment and then returns. Under Wayland programs cannot do that, so Linda asks you to switch to the call window first. `Alt+M` from another Telegram window goes to the main window, except under Wayland.
* Telegram's buttons cannot be pressed from another program there, so the add-on focuses the button and presses `Space` as soon as you release the shortcut. This applies to `Alt+M`, `Alt+S`, `Alt+E` and `Alt+N`.
* On Linux, `Space` shows a file in its folder only when Telegram identifies the new chat view. In classic or unidentified views, Telegram handles `Space`. Use `Ctrl+S` to download files in any view.
* `NVDA+Alt+V` takes the version of Telegram from Telegram's log, as program files do not carry one there.

To use different keys, open NVDA menu > Preferences > Input Gestures, expand the "Telegram Desktop Accessibility" category, and add or remove a gesture for any command.

## Controlling Telegram From the Add-on

Telegram Desktop 7.6 has a command line interface, which lets other programs control the Telegram that is running. The add-on offers all of it that is useful in daily use, without a command prompt. Press `NVDA+Alt+C` in Telegram, and choose from the list:

| Command | What it does |
|---|---|
| **Turn notifications on or off** | Turns Telegram's desktop notifications on or off, with their sound. |
| **State of notifications** | Says whether notifications, their sound and the flashing taskbar button are enabled. |
| **State of the connection** | Says whether Telegram is connected, and whether it uses a proxy. |
| **Turn the proxy on or off** | Then says which proxy is in use. |
| **Switch to the next proxy** | Then says which proxy is in use. |
| **Use the proxy settings of the system** | Uses the proxy set in Windows. |
| **Proxies** | Lists the saved proxies, to use, check or remove one, check all of them, or add one from its link. A check says how fast each proxy answers. |
| **Current theme** | Says the name of the theme and whether night mode is on. |
| **Apply a theme from a file** | Asks for a `.tdesktop-theme` or `.tdesktop-palette` file. |
| **Return to the default theme** | |
| **Chat folders** | Lists the folders, to hear what is in one, rename it, change its icon or color, or move it, and says how many folders the account can have. With several accounts, it first asks for one of them, by the names of its folders. Folders cannot be created or deleted this way. Colors, and another folder before All Chats, need Telegram Premium. |
| **Check for updates of Telegram** | Says whether an update is ready, on its way, or not needed. |
| **Open Telegram's settings** | Needs no permission. |
| **How to allow these commands** | Shows the explanation of the permission again. |

After most changes, Telegram offers to undo them for a few seconds: press `Ctrl+Z` in Telegram.

### Allowing It the First Time

Telegram does not let other programs control it until you have agreed. The add-on guides you through that the first time:

1. Choose a command. The add-on explains the permission. Nothing is sent to Telegram until you choose **Continue**.
2. Telegram shows a box named "Local automation". Its buttons are **Enable**, **Cancel** and **Not sure**, in English in every display language. Their order changes each time, so listen before you press one. Press `Tab` until you hear "Enable", and press `Enter`.
3. Telegram asks a second time. Choose **Enable** again.
4. Use the command again. From then on, Telegram no longer asks.

Telegram changes the order of the buttons on purpose, so that only a person can press them. The add-on therefore never presses them for you. If you chose another button, use the command again, and Telegram asks again.

> **Before you agree:** the permission is not for this add-on alone. Any program that runs under your user account can then control Telegram: change its proxy, theme and notifications, lock it, edit chat folders, and read chat IDs and the titles of its windows. Telegram Desktop 7.6 has no setting to take the permission back. If you do not want this, choose **Cancel**. Everything else in the add-on works without it.

### If a Command Does Not Work

* "Telegram is locked": enter Telegram's passcode first.
* "Telegram cannot be reached": the add-on finds the data folder of a Telegram started with `-workdir`, unless it was given as a relative path. Use a full path in the shortcut that starts Telegram.
* "This installation of Telegram cannot be controlled from the add-on": Telegram's program cannot be started by other programs, as with Flatpak on Linux.
* "This installation of Telegram does not update itself": updates come from the store or the package manager.

The other options of Telegram's command line are not in the list: `--quit` is `Ctrl+Q`, the options for changing folders with JSON are for scripts, and the rest apply only while Telegram starts. `Telegram.exe --help` describes them all.

## Keyboard Shortcuts

> In the "Provided by" column, `Add-on` identifies shortcuts provided by this add-on and `Telegram Desktop` identifies shortcuts built into Telegram Desktop.
>
> **Tip:** you can customize the add-on shortcuts from NVDA menu > Preferences > Input Gestures.
>
> The tables list the default shortcuts of Telegram Desktop 7.6 for Windows.

### Window

| Shortcut | Provided by | Function |
|---|---|---|
| **Alt+M** | Add-on | Open the main menu |
| **NVDA+Alt+C** | Add-on | Open the list of Telegram control commands |
| **NVDA+Alt+V** | Add-on | Open the versions of Telegram Desktop and the add-on, and the state of Telegram's screen reader mode, in a read-only window |
| **Shift+Question Mark** | Telegram Desktop | Show Telegram's own list of shortcuts, outside text fields |
| **Ctrl+W / Ctrl+F4** | Telegram Desktop | Close the window; the main window goes to the system tray when Telegram is set to stay there |
| **Ctrl+Shift+W** | Telegram Desktop | Close the other windows |
| **Ctrl+Shift+T** | Telegram Desktop | Reopen the closed window |
| **Ctrl+M** | Telegram Desktop | Minimize the window |
| **Ctrl+L** | Telegram Desktop | Lock Telegram, when a passcode is set |
| **Ctrl+Q** | Telegram Desktop | Quit Telegram |
| **Ctrl+Z** | Telegram Desktop | Undo the last action while Telegram offers Undo, such as after a change of the proxy or theme |
| **Esc** | Telegram Desktop | Exit, go back, or cancel the current action |

### Chats

| Shortcut | Provided by | Function |
|---|---|---|
| **Alt+1** | Add-on | Move focus to the chat list |
| **Up / Down / Page Up / Page Down / Home / End** | Telegram Desktop | Move in the chat list |
| **Enter** | Telegram Desktop | Open the chat |
| **Ctrl+Page Down / Alt+Down** | Telegram Desktop | Move to the next chat |
| **Ctrl+Page Up / Alt+Up** | Telegram Desktop | Move to the previous chat |
| **Ctrl+Alt+Home / Ctrl+Alt+End** | Telegram Desktop | Move to the first or last chat |
| **Ctrl+Tab / Ctrl+Shift+Tab** | Telegram Desktop | Switch between recent chats; release Ctrl to open the chosen one |
| **Ctrl+1 through Ctrl+8** | Telegram Desktop | Open a pinned chat by its number, when there are no folders |
| **Ctrl+0** | Telegram Desktop | Open Saved Messages |
| **Ctrl+9** | Telegram Desktop | Open Archived Chats |
| **Ctrl+J** | Telegram Desktop | Open contacts |
| **Ctrl+R** | Telegram Desktop | Mark the chat as read, in the chat list |
| **Ctrl+Backslash** | Telegram Desktop | Open the menu of the chat |
| **Ctrl+Right Bracket** | Telegram Desktop | Preview the chat |
| **Shift+Space** | Telegram Desktop | Select the chat in the chat list; then Space selects or unselects others |

### Folders

| Shortcut | Provided by | Function |
|---|---|---|
| **Alt+4** | Add-on | Move focus to the selected chat folder in the side bar |
| **Up / Down / Home / End** | Telegram Desktop | Move in the side bar; Enter opens the folder |
| **Ctrl+Shift+Down** | Telegram Desktop | Move to the next folder |
| **Ctrl+Shift+Up** | Telegram Desktop | Move to the previous folder |
| **Ctrl+1** | Telegram Desktop | Open All Chats |
| **Ctrl+2 through Ctrl+7** | Telegram Desktop | Open a folder by its number |
| **Ctrl+8** | Telegram Desktop | Open the last folder |

### Messages

The keys of Telegram Desktop for the focused message work in its screen reader mode.

| Shortcut | Provided by | Function |
|---|---|---|
| **Alt+2** | Add-on | Move focus to the message list |
| **Enter** | Add-on | Reply to the focused message |
| **Backspace** | Add-on | Edit the focused message |
| **Ctrl+Enter** | Add-on | Open the link in the focused message, or choose one of its links |
| **Left Arrow** | Add-on | Read the sender and text of the original message the focused reply answers |
| **Ctrl+S** | Add-on | Save the files or photos in the focused message, or in the selected messages when it is one of them |
| **Space** | Add-on | Download the file in the focused message, or show it in its folder |
| **Space** | Telegram Desktop | Play or pause the focused voice message, music or round video; while messages are selected, select or unselect the focused one |
| **Up / Down / Page Up / Page Down / Home / End** | Telegram Desktop | Move in the message list |
| **Ctrl+Space** | Telegram Desktop | Select the focused message |
| **Shift+Up / Shift+Down** | Telegram Desktop | Extend the selection of messages |
| **Ctrl+C** | Telegram Desktop | Copy the selected messages or text |
| **Delete / Backspace** | Telegram Desktop | Delete the selected messages |
| **Esc** | Telegram Desktop | Cancel the selection |
| **Shift+Left / Shift+Right** | Telegram Desktop | Extend text selected with the mouse; with Alt by word, with Home or End to the start or end |

### Writing Messages

| Shortcut | Provided by | Function |
|---|---|---|
| **Alt+D** | Add-on | Move focus to the message input field |
| **Enter / Ctrl+Enter** | Telegram Desktop | Send the message, as chosen in Telegram's settings |
| **Up** | Telegram Desktop | Edit the last message sent, when the field is empty |
| **Ctrl+Up / Ctrl+Down** | Telegram Desktop | Reply to the previous or next message; past the last one, the reply is canceled |
| **Ctrl+O** | Telegram Desktop | Attach a file |
| **Ctrl+Shift+V** | Telegram Desktop | Paste as plain text |
| **Ctrl+S** | Telegram Desktop | Put the message aside, or bring it back |
| **Ctrl+R** | Telegram Desktop | Record a voice message, in a chat |
| **Up / Down / Left / Right** | Telegram Desktop | Move in the suggested emoji, stickers, names and commands; Enter chooses |

### Selected Text

| Shortcut | Provided by | Function |
|---|---|---|
| **Ctrl+B** | Telegram Desktop | Bold |
| **Ctrl+I** | Telegram Desktop | Italic |
| **Ctrl+U** | Telegram Desktop | Underline |
| **Ctrl+Shift+X** | Telegram Desktop | Strikethrough |
| **Ctrl+Shift+M** | Telegram Desktop | Monospace |
| **Ctrl+Shift+Period** | Telegram Desktop | Quote |
| **Ctrl+Shift+P** | Telegram Desktop | Spoiler |
| **Ctrl+K** | Telegram Desktop | Create or edit a link |
| **Ctrl+Shift+D** | Telegram Desktop | Insert a date |
| **Ctrl+Shift+N** | Telegram Desktop | Remove formatting / plain text |

### Calls

Mute, camera, answer and decline work while the window of the call is in front. Telegram Desktop has no key to hang up, so the add-on provides one, which also works from the main window.

| Shortcut | Provided by | Function |
|---|---|---|
| **Ctrl+Shift+K** | Telegram Desktop | Start a call in the open chat |
| **Enter** | Telegram Desktop | Answer the incoming call, or start the call that waits for confirmation |
| **Esc** | Telegram Desktop | Decline the incoming call, or leave full screen |
| **Ctrl+Shift+I** | Telegram Desktop | Mute or unmute the microphone |
| **Ctrl+Shift+O** | Telegram Desktop | Turn the camera on or off |
| **Alt+N** | Add-on | Decline the incoming call, or end the call in progress |

### Voice Messages and Music

| Shortcut | Provided by | Function |
|---|---|---|
| **Alt+S** | Add-on | Switch the playback speed of voice messages |
| **Alt+E** | Add-on | Close the audio player |
| **Media keys** | Telegram Desktop | Play, pause, stop, previous, next |

### Search

| Shortcut | Provided by | Function |
|---|---|---|
| **Ctrl+F** | Telegram Desktop | Search in the open chat, or in all chats when none is open |
| **F3 / Shift+F3** | Telegram Desktop | Move to the next or previous result in the chat |
| **Esc** | Telegram Desktop | Exit search |

### Quick Share Panel

| Shortcut | Provided by | Function |
|---|---|---|
| **Up / Down / Page Up / Page Down** | Telegram Desktop | Navigate the panel |
| **Enter** | Telegram Desktop | Select a chat |
| **Backspace / Delete** | Telegram Desktop | Remove a chat |
| **Ctrl+Enter** | Telegram Desktop | Send the message |

### Media Viewer

| Shortcut | Provided by | Function |
|---|---|---|
| **Space / Enter / K** | Telegram Desktop | Play or pause the video |
| **Hold Space** | Telegram Desktop | Play at double speed |
| **Left / Right** | Telegram Desktop | Previous or next media; in full screen, seek |
| **J / L** | Telegram Desktop | Seek backward or forward |
| **Comma / Period** | Telegram Desktop | Previous or next frame, while paused |
| **Alt+Left / Alt+Right** | Telegram Desktop | Previous or next chapter |
| **0 through 9** | Telegram Desktop | Jump to 0% through 90% of the video, in full screen |
| **Ctrl+F / Ctrl+Enter / Alt+Enter** | Telegram Desktop | Turn full screen on or off |
| **H / V** | Telegram Desktop | Flip horizontally or vertically |
| **Ctrl+Plus / Ctrl+Minus** | Telegram Desktop | Zoom in or out |
| **Ctrl+0** | Telegram Desktop | Reset the zoom |
| **Ctrl+S** | Telegram Desktop | Save the media |
| **Ctrl+C** | Telegram Desktop | Copy the media |
| **Esc** | Telegram Desktop | Leave full screen, or close the viewer |

### Instant View

| Shortcut | Provided by | Function |
|---|---|---|
| **Ctrl+Plus / Ctrl+Minus** | Telegram Desktop | Zoom the page |
| **Ctrl+0** | Telegram Desktop | Reset the zoom |
| **Ctrl+F** | Telegram Desktop | Search the page |
| **Esc** | Telegram Desktop | Close Instant View |

### Photo Editor

| Shortcut | Provided by | Function |
|---|---|---|
| **Shift+Question Mark** | Telegram Desktop | Show the editor's own list of shortcuts |
| **Ctrl+Z / Ctrl+Shift+Z** | Telegram Desktop | Undo or redo |
| **Ctrl+V** | Telegram Desktop | Paste an image, sticker, file or link |
| **Ctrl+D** | Telegram Desktop | Duplicate the selected object |
| **Ctrl+S** | Telegram Desktop | Flip the selected object horizontally |
| **Ctrl+Right Bracket / Ctrl+Left Bracket** | Telegram Desktop | Raise or lower the selected object one step |
| **Delete** | Telegram Desktop | Delete the selected object |

### Mouse Shortcuts

| Shortcut | Provided by | Function |
|---|---|---|
| **Double-click a message** | Telegram Desktop | Reply or react, as chosen in Telegram's settings |
| **Ctrl+click a chat** | Telegram Desktop | Open the chat in a new window |
| **Alt+click a chat** | Telegram Desktop | Preview the chat |
| **Ctrl+click the name** | Telegram Desktop | Open a bot profile from an inline message |
| **Shift+scroll / Ctrl+scroll** | Telegram Desktop | Speed up in-chat navigation |
| **Alt+drag** | Telegram Desktop | Select text instead of opening links |
| **Middle button and drag** | Telegram Desktop | Scroll the chat automatically |
| **Drag outside the messages** | Telegram Desktop | Select messages |
| **Hover over the timestamp** | Telegram Desktop | Show message information |
| **Hover over a poll percentage** | Telegram Desktop | Show the number of votes |
| **Drag a message to a chat in the list** | Telegram Desktop | Forward the message to that chat |
| **Back** | Telegram Desktop | Exit Archived Chats |
| **Upload a picture and click its preview** | Telegram Desktop | Edit media |
| **Right-click the Send button** | Telegram Desktop | Send silently or schedule a message |

### Commands Without a Default Key

Telegram Desktop also has commands without a key: open the first to sixth account, send, send silently, schedule, apply an AI style to the text, open the article editor, turn the link preview on or off, turn full screen on or off for a video, open scheduled messages, archive the chat, record a round video, and open the recent actions of a group. Give them a key in Telegram's Settings > Chat Settings > Keyboard shortcuts, where the other keys listed can be changed too.

The commands of the add-on without a default key are to turn Telegram's notifications on or off, report the state of its connection, turn its proxy on or off, and switch to its next proxy. Give them a key in NVDA's Input Gestures dialog.

## Known Limitations

* When a message has several files or photos, `Ctrl+S` saves all of them. It is not yet possible to download only one of them, such as the third of five files. If you need only the first file, press the Applications key or `Shift+F10` on the message and choose Save As. That works in the new chat view, which Telegram Desktop uses by default since 7.3.4, and not for photos. `Space` shows the first file in its folder, or downloads all of them if the first has not been downloaded.
* The add-on cannot open a photo, video or document inside Telegram, because Telegram offers no way to do so from the keyboard. Save it, or show it in its folder, and open it from there.
* In Telegram's classic chat view, `Space` does not act on files, because the menu there does not tell whether a file has been downloaded. `Ctrl+S` works in both views.

## Implementation

Telegram Desktop's patched Qt accessibility provider exposes RTTI-based UIA class names. The add-on identifies the chat list as `Dialogs::InnerWidget`, allowing it to work independently of the localized accessible name. The main menu command finds Telegram's native button by UIA point hit-testing near the top-left corner, supporting both `Dialogs::Widget` and folder-sidebar layouts, then falls back to the existing provider-side subtree query.

Telegram's call panel builds every control as a `Ui::CallButton`, laid out as screen sharing, camera, cancel or decline, answer or hang up, microphone, add people. Only the camera and the microphone carry a device-selection corner button, so the add-on recognizes those two by that corner button and the buttons to decline and to hang up by their place in the row. No translated name is read to find a control; a name is only read back to report the action, because each button is named after what pressing it does.

The commands of `NVDA+Alt+C` run Telegram's own program with the option for the command, such as `--proxy list --json`. That process passes the command to the running Telegram and prints its answer as JSON. Answers and errors have fixed English words, so no translated text is involved. The add-on runs it in the background, one command at a time, and only for Telegram 7.6 or later, because an earlier version would not know the options. It reads the command line of the running Telegram to name the same data folder. Proxy links, which hold passwords, and changes of folders go through a pipe, so that other programs cannot read them from the command line. A change of folders names the revision it was based on, so Telegram refuses it when the folders have changed since. The code is in `globalPlugins/_telegramCli.py`.

Telegram gives each part of a message a cell of its own, such as the sender, the message replied to, the text and the time. Since Telegram Desktop 7.5.4 every cell carries a fixed identifier, exposed as its UIA AutomationId, and holds the text of its part as its name. The add-on finds a reply by its `reply` cell alone, so replies are recognised in every display language, and a colon in a message, a sender's name or a forward source is never taken for a reply. Telegram words that cell as "In reply to {name}: {text}" and has no separate cell for the name, so the name is taken to end at the first colon: a name that has a colon itself is cut there, with the rest of it read as part of the original message. Where a translation has no colon, reading like Unigram keeps Telegram's reading. When reading like LINE MR, the original message goes before the line that opens with the text of the `delivery` cell. For `Left Arrow`, the add-on knows Telegram's translations of that wording and leaves out all but the name and the text. In a language whose wording it does not know, it reads the whole cell. Either way, no part of the original message is lost.

The reading adjustments use the same identifiers, in messages and in the chat list, so nothing is guessed from the order or wording of the parts. Only "Seen" shares its cell with other states, but Telegram labels that cell "Seen" whatever the state is, so a message has been read when the text of the cell equals its label. The add-on learns the word this way for the chat list, which has no such label; until a read message has been met, it recognises the word there by Telegram's translations. The navigation and player commands find their target by the class path in its AutomationId. `Enter` and `Backspace` open the message's context menu and choose Reply or Edit by the words of the command, because the menu has no identifiers. "Reply" is learned from the label of the `reply` cell, with Telegram's translations for when that is not enough; "Edit" appears in no label, so only its translations can find it.

`Ctrl+S` and `Space` are claimed only when the cells of the focused message show a file or a photo, which their identifiers tell in every display language. To save, the add-on selects the message with Telegram's `Ctrl+Space`, waits until Telegram reports it as selected, and chooses Download Selected or Save Selected from the message's menu. Telegram selects all the files of a message together, and its menu has no command for a photo, and only one for the first of several files, unless the mouse is on them. `Space` chooses Show in Folder from the menu, and saves in the same way when that command is missing. The menu has no identifiers, so these commands are found by Telegram's translations. No position on the screen is used.

Telegram exposes no property for its screen reader mode, but keeps a bar at the top of each main window for exactly as long as the mode is active. The bar has no accessible name, so `NVDA+Alt+V` looks for its class directly inside the window, and no translated text is involved. Hidden widgets are not in the UIA tree, so a readable window without the bar means that the mode is disabled. The Telegram version comes from the program file.

On Linux there is no UI Automation, and Telegram's controls do not give their class names over AT-SPI. `appModules/_telegramAtSpi.py` therefore replaces the functions that find and press controls, and everything else is shared. It tells controls apart by role, state and place in the tree, never by a translated name: the message list is the only list where several rows can be selected, the folder list is the only one that offers its selection, and the main menu button is the only visible menu button. The app module extends Linda's own one for Telegram, so that nothing of it is lost.

A global plug-in owns every command and resolves this add-on's app module by its qualified owner, avoiding the shared `appModules/telegram.py` lookup when another add-on wins it. Defining the commands once, in a plug-in that is always running, is what keeps a single reassignable entry per command in NVDA's Input Gestures dialog; each command checks the foreground itself and passes its gesture on when Telegram is not in front.

## Community and Support

* **Official Telegram channel**: [tdesktopnvda](https://t.me/tdesktopnvda)
* **Telegram user group**: [tdesktopnvda_group](https://t.me/tdesktopnvda_group)
* **Source code and issue tracking**: [keyang556/tdesktopnvda](https://github.com/keyang556/tdesktopnvda)
* **Developer contact**: [Ken Chang](https://t.me/Keyang556) <lindsay714322@gmail.com>

## Credits

The navigation, player, reply and edit commands and the reading adjustments were adapted from [UnigramPlus](https://github.com/Kostya-Gladkiy/UnigramPlus) by Kostya Gladkiy. The translations into languages other than Chinese and part of the Russian one come from its translators. Telegram's own terms come from its [official language files](https://translations.telegram.org/). Text without a translation is shown in English.

## Supported Versions

* Telegram Desktop 7.6 or later for Windows, or for Linux with Linda.
* NVDA 2024.1 or later.

## Build From Source

From this repository:

```powershell
uv run scons
```

The generated `.nvda-addon` package can be installed through NVDA's Add-on Store.
