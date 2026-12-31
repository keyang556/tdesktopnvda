# Telegram 电脑版 NVDA 无障碍附加组件

* 作者：[Ken Chang](https://t.me/Keyang556)
* [Telegram 频道](https://t.me/tdesktopnvda)
* [Telegram 用户群组](https://t.me/tdesktopnvda_group)

## 概述

Telegram 电脑版 NVDA 无障碍附加组件适用于 Windows 版 Telegram Desktop。此附加组件提供直接导航命令和挂断通话的快捷键，可通过 Telegram 官方命令行界面控制 Telegram，提供三种回复消息的朗读方式，并保留 Telegram 原有的无障碍行为和控件名称。

## 功能

* `Alt+1` 将焦点移到聊天列表中已选中的聊天；没有选中项目时，则移到第一个聊天。
* `Alt+M` 打开 Telegram 主菜单。
* `Alt+2`、`Alt+4` 和 `Alt+D` 分别将焦点移到当前聊天的消息列表、侧栏中已选中的聊天文件夹，以及消息输入框。
* 在消息上按 `Ctrl+Enter` 会打开其中的链接；如果有多个链接，则列出供选择。只提供网页、电子邮件和 Telegram 链接，消息中的文件路径永远不会被打开。在其他位置（例如消息输入框），`Ctrl+Enter` 会原样交给 Telegram。
* 回复消息有三种朗读方式，可在 NVDA 设置中选择：Telegram 默认，先读出整条原消息再读回复；类似 Unigram，先读出回复的对象，然后只读回复内容；类似 LINE MR，先读回复内容，再读“原消息：”加上原消息的内容。默认为类似 Unigram。除“原消息”之外，都保留 Telegram 本身的用语，因此会跟随 Telegram 的界面语言。
* 在回复消息上按 `左方向键` 会读出原消息的发送者名称和完整内容，与 UnigramPlus 相同，例如“Bob: Meet at 10:30?”。此功能不受所选朗读方式影响。
* 在消息上按 `Enter` 会回复该消息，按 `Backspace` 会编辑该消息。已选择消息时，`Backspace` 仍会按 Telegram 原有的行为删除所选消息。
* Telegram 位于前台时，当前聊天收到的新消息会自动朗读，自己的消息则不朗读。可在附加组件的设置中关闭。
* Telegram 位于前台时，你在当前聊天发送的消息送出后会播放声音；大文件则在上传完成后播放。在“我的收藏”中，Telegram 不提供发送状态，因此消息一出现就播放声音，且不朗读该消息。可在附加组件的设置中关闭。
* 在消息上按 `Ctrl+S` 会保存其中的文件、照片、视频或录音；一条消息有多个文件时会全部保存。在文件上按 `空格键` 会下载该文件，已下载时则在文件夹中显示。两者都使用 Telegram 本身的菜单，不会移动鼠标。在其他消息上、已选择其他消息时，以及其他任何位置，这两个按键都会原样交给 Telegram：`空格键` 仍可播放或暂停语音消息、音乐和视频消息，消息输入框中的 `Ctrl+S` 也保持 Telegram 原有的功能。
* `Alt+S` 切换语音消息的播放速度并读出新的速度，`Alt+E` 关闭音频播放器，焦点都会留在原处。
* 加入 UnigramPlus 对消息和聊天列表的朗读调整，每一项都有各自的设置。省略聊天列表内容的项目默认关闭。
* `Alt+N` 可拒接来电或挂断通话，在 Telegram 主窗口中也能使用，并用 Telegram 自己的措辞报出所执行的操作。Telegram Desktop 从 7.6 开始为其他通话功能提供官方快捷键，因此附加组件不再提供：`Enter` 接听、`Ctrl+Shift+I` 开关麦克风、`Ctrl+Shift+O` 开关摄像头。
* `NVDA+Alt+C` 会列出通过 Telegram 官方命令行界面控制 Telegram 的命令，包括通知、连接、代理、主题、聊天文件夹和更新。第一次使用时，附加组件会引导你完成 Telegram 要求的授权。
* `NVDA+Alt+V` 会打开只读窗口，显示 Telegram Desktop 和本附加组件的版本，以及 Telegram 的屏幕阅读器模式是否启用，与 UnigramPlus 相同。按 `Escape` 可关闭窗口。
* 所有命令都会列在 NVDA 的“输入手势”对话框中，归类于“Telegram Desktop Accessibility”，因此可以自行更改或移除默认快捷键。在 Telegram 以外的程序中，按键会原样传给该程序。
* 主菜单的结构性控件（例如个人资料和账号）、未命名的输入栏控件，以及顶栏的建议项，都会获得可用的无障碍标签。Telegram 已提供的真实名称始终保留。
* 当 UnigramPlus 或其他附加组件占用 Telegram 共用的 app module 名额时，会由前台感知的回退机制继续提供这些快捷键和标签，且不会在 Telegram 以外绑定按键。
* 聊天和通话控件的识别使用 Telegram 稳定的 UIA 类信息，不使用翻译后的控件名称，因此不受 Telegram 界面语言影响。
* 只公开 Telegram 内部 C++ 类路径的控件不再朗读该路径；Telegram 提供的其他名称不会被替换。

## 使用方法

安装附加组件并按提示重新启动 NVDA 后，即可在 Telegram 主窗口使用这些快捷键，无需额外配置。只有 `NVDA+Alt+C` 的命令需要 Telegram 的授权，请参阅“从附加组件控制 Telegram”。

要选择回复的朗读方式，请打开“NVDA 菜单”>“首选项”>“设置”，选择“Telegram 电脑版无障碍支持”类别，再从“回复的朗读方式”中选择。以 Alice 用“Sounds good”回复 Bob 的“Meet at 10:30?”为例：

| 选项 | 朗读内容 |
|---|---|
| **Telegram 默认（不更改）** | Alice，In reply to Bob: Meet at 10:30?，Sounds good，Received at 2:55 PM |
| **类似 Unigram：只读回复内容**（默认） | Alice，In reply to Bob，Sounds good，Received at 2:55 PM |
| **类似 LINE MR：先读回复内容，再读原消息** | Alice，In reply to Bob，Sounds good，原消息：Meet at 10:30?，Received at 2:55 PM |

`左方向键` 不受此设置影响。在不是回复的消息上按 `左方向键`，NVDA 会提示这条消息不是回复。在其他位置（例如消息输入框），`左方向键` 的功能与平常相同。

同一类别中还有以下设置：

| 设置 | 默认 | 作用 |
|---|---|---|
| **读出发送者名称** | 所有消息 | 选择在自己的消息、收到的消息、两者或都不读出发送者。群组成员的名称始终会读出。 |
| **自己的消息以“您”代替“我”** | 开启 | 代替 Telegram 对自己消息的发送者用语。 |
| **省略消息中的“已读”** | 开启 | 不读出自己消息的“已读”。“未读”仍会最先读出。 |
| **先读消息文字，再读媒体信息** | 关闭 | 先读图片、视频或文件的说明文字，再读类型、名称和大小。 |
| **省略聊天列表中的“已收到”和“已读”** | 关闭 | 不读出最后一条消息的这两种状态。“未读”、发送中和发送失败仍会读出。 |
| **聊天列表中聊天类型的朗读位置** | 在聊天名称之前 | 在聊天名称之前或之后读出群组、频道或机器人等类型，或完全不读出。 |
| **在聊天列表中读出已静音的聊天** | 开启 | 关闭后不读出聊天已静音。 |
| **当前聊天收到新消息时自动朗读** | 开启 | Telegram 位于前台时，自动朗读当前聊天中他人发来的消息。 |
| **消息发送后播放声音** | 开启 | 自己在当前聊天的消息送出后播放声音。 |
| **进入聊天列表和消息列表时省略列表名称** | 关闭 | 焦点进入这两个列表时，直接读出所在的聊天或消息。 |

如果 `Alt+1` 找不到聊天列表或列表为空，NVDA 会说明原因。如果当前 Telegram 界面没有主菜单，按下 `Alt+M` 时 NVDA 会提示主菜单不可用。找不到对应的按钮时，`Alt+N` 会提示当前不在通话中。通话在独立窗口中进行，因此即使 Telegram 主窗口在前台，`Alt+N` 仍然可用。Telegram 自己的通话快捷键只在通话窗口中有效；有来电时，Telegram 会将该窗口带到前台。

其他导航和播放器命令在找不到目标或没有播放内容时也会提示；消息无法回复或编辑时，`Enter` 和 `Backspace` 会说明。`Alt+4` 需要在侧栏显示聊天文件夹。

`NVDA+Alt+V` 显示的是 Telegram 本身的屏幕阅读器模式。Telegram 检测到屏幕阅读器时会启用此模式，并在启用期间于窗口顶部显示横幅。如果 NVDA 正在运行却显示“已禁用”，很可能是之前在 Telegram 中禁用了此模式：请打开 Telegram 的“设置”>“高级设置”，在“屏幕阅览器”部分关闭“禁用屏幕阅览器模式”（英文界面为“Disable screen reader mode”）。只有在此模式被禁用时，Telegram 才会显示该选项。“无法判断”表示无法读取 Telegram 主窗口，例如主窗口已最小化到系统托盘。

若要改用其他按键，请打开“NVDA 菜单”>“首选项”>“输入手势”，展开“Telegram Desktop Accessibility”分类，再为任一命令添加或移除手势。

## 将 Telegram 切换为简体中文

1. 打开 Telegram，按下 **Main menu** 按钮。
2. 按 `Tab` 找到 **Settings**，再按 `Enter`。
3. 按 `Tab` 找到 **Language**，再按 `Enter`。
4. 选择 **简体中文**。
5. 找到 **OK** 并按下，完成语言切换。

## 从附加组件控制 Telegram

Telegram Desktop 7.6 加入了官方命令行界面（CLI），让其他程序可以控制正在运行的 Telegram。附加组件整合了其中日常用得到的所有功能，不需要打开命令提示符。在 Telegram 中按 `NVDA+Alt+C`，再从列表中选择：

| 命令 | 作用 |
|---|---|
| **开启或关闭通知** | 开启或关闭 Telegram 的桌面通知和声音。 |
| **通知状态** | 读出通知、声音和任务栏图标闪烁是否启用。 |
| **连接状态** | 读出 Telegram 是否已连接，以及是否使用代理。 |
| **开启或关闭代理** | 完成后读出当前使用的代理。 |
| **切换到下一个代理** | 完成后读出当前使用的代理。 |
| **使用系统代理设置** | 使用 Windows 中设置的代理。 |
| **代理** | 列出已保存的代理，可使用、检查或移除其中一个、检查全部，或用链接添加。检查时会读出每个代理的响应时间。 |
| **当前主题** | 读出主题名称，以及夜间模式是否启用。 |
| **从文件应用主题** | 选择 `.tdesktop-theme` 或 `.tdesktop-palette` 文件。 |
| **恢复默认主题** | |
| **聊天文件夹** | 列出文件夹，可查看内容、重命名、更改图标或颜色、移动位置，并可得知此账号最多能有几个文件夹。有多个账号时，会先用文件夹名称让你选择账号。此方式无法创建或删除文件夹。更改颜色，以及将其他文件夹移到“所有聊天”之前，需要 Telegram 高级版。 |
| **检查 Telegram 更新** | 读出更新已就绪、正在下载，或已是最新版本。 |
| **打开 Telegram 设置** | 不需要授权。 |
| **如何允许这些命令** | 再次显示授权说明。 |

大部分更改完成后，Telegram 会在几秒内提供撤销：在 Telegram 中按 `Ctrl+Z` 即可。

### 第一次使用时的授权

在你同意之前，Telegram 不会让其他程序控制它。第一次使用时，附加组件会引导你完成授权：

1. 选择任一命令，附加组件会先说明这项授权。在你选择“继续”之前，不会发送任何内容给 Telegram。
2. Telegram 会显示名为“Local automation”的对话框，其中有 **Enable**（启用）、**Cancel**（取消）和 **Not sure**（不确定）三个按钮。无论界面语言是什么，按钮都是英文，而且每次顺序都不同，请听清楚再按。按 `Tab` 直到听见“Enable”，再按 `Enter`。
3. Telegram 会再确认一次，请再次选择 **Enable**。
4. 再执行一次刚才的命令。之后 Telegram 就不会再询问。

Telegram 有意打乱按钮的顺序，确保只有用户本人能按下，因此附加组件不会替你按。如果按到其他按钮，再执行一次命令，Telegram 就会重新询问。

> **同意之前请注意：**这项授权不只给本附加组件。同意后，任何以你的用户账户运行的程序都能控制 Telegram：更改代理、主题和通知、锁定 Telegram、编辑聊天文件夹，以及读取聊天 ID 和窗口标题。Telegram Desktop 7.6 没有提供撤销这项授权的设置。如果不希望如此，请选择“取消”，附加组件的其他功能都不需要这项授权。

### 命令无法使用时

* “Telegram 已锁定”：请先输入 Telegram 的密码。
* “无法连接到 Telegram”：用 `-workdir` 指定文件夹启动的 Telegram，附加组件会自动找到该文件夹，但不支持相对路径。请在启动 Telegram 的快捷方式中使用完整路径。
* “此 Telegram 安装版本无法由附加组件控制”：其他程序无法启动 Telegram 的程序文件。
* “此 Telegram 安装版本不会自行更新”：更新由商店或软件包管理器提供。

列表中没有列入 Telegram 命令行的其他选项：`--quit` 等同于 `Ctrl+Q`，用 JSON 更改文件夹的选项供脚本使用，其余只在 Telegram 启动时有作用。运行 `Telegram.exe --help` 可查看全部说明。

## 快捷键

> “提供者”一列中，`附加组件` 表示由本附加组件提供的快捷键，`Telegram Desktop` 表示 Telegram Desktop 内置的快捷键。
>
> **提示：**附加组件的快捷键可从“NVDA 菜单”>“首选项”>“输入手势”自行更改。
>
> 表格列出的是 Telegram Desktop 7.6 for Windows 的默认快捷键。

### 窗口

| 快捷键 | 提供者 | 功能 |
|---|---|---|
| **Alt+M** | 附加组件 | 打开主菜单 |
| **NVDA+Alt+C** | 附加组件 | 打开 Telegram 控制命令列表 |
| **NVDA+Alt+V** | 附加组件 | 在只读窗口中打开 Telegram Desktop 和附加组件的版本，以及 Telegram 屏幕阅读器模式的状态 |
| **Shift+问号** | Telegram Desktop | 在文本输入框以外，显示 Telegram 自己的“快捷键与手势”列表 |
| **Ctrl+W / Ctrl+F4** | Telegram Desktop | 关闭窗口；如果 Telegram 设置为保留在系统托盘，主窗口会最小化到系统托盘 |
| **Ctrl+Shift+W** | Telegram Desktop | 关闭其他窗口 |
| **Ctrl+Shift+T** | Telegram Desktop | 重新打开已关闭的窗口 |
| **Ctrl+M** | Telegram Desktop | 最小化窗口 |
| **Ctrl+L** | Telegram Desktop | 锁定 Telegram（需已设置密码） |
| **Ctrl+Q** | Telegram Desktop | 退出 Telegram |
| **Ctrl+Z** | Telegram Desktop | 在 Telegram 显示“撤销”提示时，撤销上一个操作，例如更改代理或主题 |
| **Esc** | Telegram Desktop | 退出、返回或取消当前操作 |

### 聊天

| 快捷键 | 提供者 | 功能 |
|---|---|---|
| **Alt+1** | 附加组件 | 将焦点移到聊天列表 |
| **上 / 下 / Page Up / Page Down / Home / End** | Telegram Desktop | 在聊天列表中移动 |
| **Enter** | Telegram Desktop | 打开聊天 |
| **Ctrl+Page Down / Alt+下** | Telegram Desktop | 移到下一个聊天 |
| **Ctrl+Page Up / Alt+上** | Telegram Desktop | 移到上一个聊天 |
| **Ctrl+Alt+Home / Ctrl+Alt+End** | Telegram Desktop | 移到第一个或最后一个聊天 |
| **Ctrl+Tab / Ctrl+Shift+Tab** | Telegram Desktop | 快速切换聊天，在最近的聊天之间选择；松开 Ctrl 即打开所选聊天 |
| **Ctrl+1 至 Ctrl+8** | Telegram Desktop | 没有文件夹时，按编号打开置顶聊天 |
| **Ctrl+0** | Telegram Desktop | 打开“我的收藏” |
| **Ctrl+9** | Telegram Desktop | 打开“已归档聊天” |
| **Ctrl+J** | Telegram Desktop | 打开联系人 |
| **Ctrl+R** | Telegram Desktop | 在聊天列表中，将聊天标记为已读 |
| **Ctrl+反斜杠** | Telegram Desktop | 打开聊天菜单 |
| **Ctrl+右方括号** | Telegram Desktop | 预览聊天 |
| **Shift+空格键** | Telegram Desktop | 在列表中选择聊天；之后用空格键选择或取消选择其他聊天 |

### 文件夹

| 快捷键 | 提供者 | 功能 |
|---|---|---|
| **Alt+4** | 附加组件 | 将焦点移到侧栏中已选中的聊天文件夹 |
| **上 / 下 / Home / End** | Telegram Desktop | 在侧栏中移动；按 Enter 打开文件夹 |
| **Ctrl+Shift+下** | Telegram Desktop | 移到下一个文件夹 |
| **Ctrl+Shift+上** | Telegram Desktop | 移到上一个文件夹 |
| **Ctrl+1** | Telegram Desktop | 打开“所有聊天” |
| **Ctrl+2 至 Ctrl+7** | Telegram Desktop | 按编号打开文件夹 |
| **Ctrl+8** | Telegram Desktop | 打开最后一个文件夹 |

### 消息

Telegram Desktop 用于焦点所在消息的按键，在其屏幕阅读器模式中有效。

| 快捷键 | 提供者 | 功能 |
|---|---|---|
| **Alt+2** | 附加组件 | 将焦点移到消息列表 |
| **Enter** | 附加组件 | 回复所选消息 |
| **Backspace** | 附加组件 | 编辑所选消息 |
| **Ctrl+Enter** | 附加组件 | 打开所选消息中的链接，或从其中的多个链接中选择一个 |
| **左方向键** | 附加组件 | 读出所选回复消息所回复的原消息的发送者和内容 |
| **Ctrl+S** | 附加组件 | 保存所选消息中的文件或照片；该消息已被选择时，保存所有选择的消息 |
| **空格键** | 附加组件 | 下载所选消息中的文件，或在文件夹中显示 |
| **空格键** | Telegram Desktop | 播放或暂停所选的语音消息、音乐或视频消息；已选择消息时，则选择或取消选择焦点所在的消息 |
| **上 / 下 / Page Up / Page Down / Home / End** | Telegram Desktop | 在消息列表中移动 |
| **Ctrl+空格键** | Telegram Desktop | 选择焦点所在的消息 |
| **Shift+上 / Shift+下** | Telegram Desktop | 扩展消息的选择范围 |
| **Ctrl+C** | Telegram Desktop | 复制选中的消息或文本 |
| **Delete / Backspace** | Telegram Desktop | 删除选中的消息 |
| **Esc** | Telegram Desktop | 取消选择 |
| **Shift+左 / Shift+右** | Telegram Desktop | 扩展用鼠标选中的文本；加上 Alt 以单词为单位，改用 Home 或 End 则扩展到开头或结尾 |

### 撰写消息

| 快捷键 | 提供者 | 功能 |
|---|---|---|
| **Alt+D** | 附加组件 | 将焦点移到消息输入框 |
| **Enter / Ctrl+Enter** | Telegram Desktop | 发送消息，取决于 Telegram 设置中的选择 |
| **上** | Telegram Desktop | 输入框为空时，编辑最后发送的消息 |
| **Ctrl+上 / Ctrl+下** | Telegram Desktop | 回复上一条或下一条消息；超过最后一条时取消回复 |
| **Ctrl+O** | Telegram Desktop | 添加附件 |
| **Ctrl+Shift+V** | Telegram Desktop | 粘贴为纯文本 |
| **Ctrl+S** | Telegram Desktop | 暂存或恢复消息 |
| **Ctrl+R** | Telegram Desktop | 在聊天中录制语音消息 |
| **上 / 下 / 左 / 右** | Telegram Desktop | 在建议的表情符号、贴纸、名称和命令中移动；按 Enter 选择 |

### 选中的文本

| 快捷键 | 提供者 | 功能 |
|---|---|---|
| **Ctrl+B** | Telegram Desktop | 粗体 |
| **Ctrl+I** | Telegram Desktop | 斜体 |
| **Ctrl+U** | Telegram Desktop | 下划线 |
| **Ctrl+Shift+X** | Telegram Desktop | 删除线 |
| **Ctrl+Shift+M** | Telegram Desktop | 等宽 |
| **Ctrl+Shift+句号** | Telegram Desktop | 引用 |
| **Ctrl+Shift+P** | Telegram Desktop | 遮罩 |
| **Ctrl+K** | Telegram Desktop | 创建或编辑链接 |
| **Ctrl+Shift+D** | Telegram Desktop | 插入日期 |
| **Ctrl+Shift+N** | Telegram Desktop | 清除格式／纯文本 |

### 通话

开关麦克风、开关摄像头、接听和拒接需在通话窗口位于前台时使用。Telegram Desktop 没有挂断通话的快捷键，因此由附加组件提供，且在主窗口中也能使用。

| 快捷键 | 提供者 | 功能 |
|---|---|---|
| **Ctrl+Shift+K** | Telegram Desktop | 在当前聊天中发起通话 |
| **Enter** | Telegram Desktop | 接听来电，或开始等待确认的通话 |
| **Esc** | Telegram Desktop | 拒接来电，或退出全屏 |
| **Ctrl+Shift+I** | Telegram Desktop | 开启或关闭麦克风 |
| **Ctrl+Shift+O** | Telegram Desktop | 开启或关闭摄像头 |
| **Alt+N** | 附加组件 | 拒接来电，或挂断进行中的通话 |

### 语音消息和音乐

| 快捷键 | 提供者 | 功能 |
|---|---|---|
| **Alt+S** | 附加组件 | 切换语音消息的播放速度 |
| **Alt+E** | 附加组件 | 关闭音频播放器 |
| **多媒体键** | Telegram Desktop | 播放、暂停、停止、上一首、下一首 |

### 搜索

| 快捷键 | 提供者 | 功能 |
|---|---|---|
| **Ctrl+F** | Telegram Desktop | 搜索当前聊天；没有打开聊天时，搜索所有聊天 |
| **F3 / Shift+F3** | Telegram Desktop | 移到聊天中的下一个或上一个结果 |
| **Esc** | Telegram Desktop | 退出搜索 |

### 快速分享面板

| 快捷键 | 提供者 | 功能 |
|---|---|---|
| **上 / 下 / Page Up / Page Down** | Telegram Desktop | 在面板中导航 |
| **Enter** | Telegram Desktop | 选择聊天 |
| **Backspace / Delete** | Telegram Desktop | 移除聊天 |
| **Ctrl+Enter** | Telegram Desktop | 发送消息 |

### 媒体查看器

| 快捷键 | 提供者 | 功能 |
|---|---|---|
| **空格键 / Enter / K** | Telegram Desktop | 播放或暂停视频 |
| **按住空格键** | Telegram Desktop | 以两倍速播放 |
| **左 / 右** | Telegram Desktop | 上一个或下一个媒体；全屏时为快退或快进 |
| **J / L** | Telegram Desktop | 快退或快进 |
| **逗号 / 句号** | Telegram Desktop | 暂停时逐帧浏览：上一帧或下一帧 |
| **Alt+左 / Alt+右** | Telegram Desktop | 上一章或下一章 |
| **0 至 9** | Telegram Desktop | 全屏时跳转至视频的 0% 至 90% 处 |
| **Ctrl+F / Ctrl+Enter / Alt+Enter** | Telegram Desktop | 开启或关闭全屏 |
| **H / V** | Telegram Desktop | 水平或垂直翻转 |
| **Ctrl+加号 / Ctrl+减号** | Telegram Desktop | 放大或缩小 |
| **Ctrl+0** | Telegram Desktop | 重置缩放 |
| **Ctrl+S** | Telegram Desktop | 保存媒体 |
| **Ctrl+C** | Telegram Desktop | 复制媒体 |
| **Esc** | Telegram Desktop | 退出全屏，或关闭查看器 |

### 即时预览

| 快捷键 | 提供者 | 功能 |
|---|---|---|
| **Ctrl+加号 / Ctrl+减号** | Telegram Desktop | 缩放页面 |
| **Ctrl+0** | Telegram Desktop | 重置缩放 |
| **Ctrl+F** | Telegram Desktop | 搜索页面 |
| **Esc** | Telegram Desktop | 关闭即时预览 |

### 照片编辑器

| 快捷键 | 提供者 | 功能 |
|---|---|---|
| **Shift+问号** | Telegram Desktop | 显示编辑器自己的快捷键列表 |
| **Ctrl+Z / Ctrl+Shift+Z** | Telegram Desktop | 撤销或重做 |
| **Ctrl+V** | Telegram Desktop | 粘贴图片、贴纸、文件或链接 |
| **Ctrl+D** | Telegram Desktop | 复制一份所选对象 |
| **Ctrl+S** | Telegram Desktop | 水平翻转所选对象 |
| **Ctrl+右方括号 / Ctrl+左方括号** | Telegram Desktop | 将所选对象上移或下移一层 |
| **Delete** | Telegram Desktop | 删除所选对象 |

### 鼠标快捷操作

| 快捷键 | 提供者 | 功能 |
|---|---|---|
| **双击消息** | Telegram Desktop | 回复或表达态度，取决于 Telegram 设置中的选择 |
| **Ctrl+点击聊天** | Telegram Desktop | 在新窗口中打开聊天 |
| **Alt+点击聊天** | Telegram Desktop | 预览聊天 |
| **Ctrl+点击名称** | Telegram Desktop | 从内联消息打开机器人资料 |
| **Shift+滚动 / Ctrl+滚动** | Telegram Desktop | 加速聊天内导航 |
| **Alt+拖动** | Telegram Desktop | 选取文字而非打开链接 |
| **中键拖动** | Telegram Desktop | 自动滚动聊天 |
| **从消息向外拖动** | Telegram Desktop | 选择多条消息 |
| **将鼠标悬停在时间戳上** | Telegram Desktop | 显示消息信息 |
| **将鼠标悬停在投票百分比上** | Telegram Desktop | 显示票数 |
| **将消息拖到列表中的聊天** | Telegram Desktop | 将消息转发到该聊天 |
| **返回** | Telegram Desktop | 退出“已归档聊天” |
| **上传图片后点击预览** | Telegram Desktop | 编辑媒体 |
| **右键单击“发送”按钮** | Telegram Desktop | 无声发送或定时消息 |

### 没有默认按键的命令

Telegram Desktop 还有一些没有默认按键的命令：打开第一至第六个账号、发送、无声发送、定时消息、将 AI 风格应用到文本、打开文章编辑器、开启或关闭链接预览、切换视频全屏、打开预约消息、归档聊天、录制视频消息，以及打开群组的“近期操作”。可在 Telegram 的“设置”>“聊天设置”>“键盘快捷键”（英文界面为 Settings > Chat Settings > Keyboard shortcuts）中指定按键，也可以更改该处列出的其他按键。

附加组件没有默认按键的命令包括：开启或关闭 Telegram 通知、报告连接状态、开启或关闭代理，以及切换到下一个代理。可在 NVDA 的“输入手势”对话框中指定按键。

## 已知限制

* 一条消息有多个文件或照片时，`Ctrl+S` 会全部保存，目前还无法只下载其中一个，例如五个文件中的第三个。只需要第一个文件时，请在消息上按 `应用程序键` 或 `Shift+F10` 打开菜单，再选择“另存为”；此方式适用于新版聊天界面（Telegram Desktop 从 7.3.4 开始默认使用），但不适用于照片。`空格键` 会在文件夹中显示第一个文件；第一个文件尚未下载时，则会全部下载。
* 附加组件无法在 Telegram 内打开照片、视频或文档，因为 Telegram 没有提供用键盘打开的方式。请先保存或在文件夹中显示，再从该处打开。
* 在 Telegram 的经典聊天界面中，`空格键` 不会处理文件，因为该界面的菜单无法得知文件是否已下载。`Ctrl+S` 在两种界面中都能使用。

## 实现方式

Telegram Desktop 修补后的 Qt 无障碍提供程序会通过 UIA 公开 RTTI 类名。附加组件使用 `Dialogs::InnerWidget` 识别聊天列表，因此无需匹配本地化后的无障碍名称。主菜单命令则通过 UIA 坐标命中测试在左上角查找 Telegram 原生的按钮，同时支持 `Dialogs::Widget` 和文件夹侧栏两种布局，必要时再回退到既有的提供程序端子树查询。

Telegram 的通话面板把每个控件都创建为 `Ui::CallButton`，从左到右依次是共享屏幕、摄像头、取消或拒接、接听或挂断、麦克风、添加成员。其中只有摄像头和麦克风带有设备选择的角落按钮，因此附加组件通过该角落按钮识别这两者，拒接和挂断按钮则按它们在这一排中的位置识别。查找控件时完全不读取翻译后的名称；只有在报出操作时才读取名称，因为每个按钮的名称就是按下后会执行的操作。

`NVDA+Alt+C` 的命令会用对应的选项运行 Telegram 自己的程序，例如 `--proxy list --json`。该进程会将命令交给正在运行的 Telegram，并以 JSON 输出响应。响应和错误都使用固定的英文用语，因此不涉及任何翻译文字。附加组件会在后台运行，一次只运行一个命令，而且只用于 Telegram 7.6 或更高版本，因为较旧的版本不认识这些选项。附加组件会读取正在运行的 Telegram 的命令行，以指定相同的数据文件夹。含有密码的代理链接和文件夹的更改都通过管道发送，其他程序无法从命令行读取。更改文件夹时会附上所依据的修订版本，如果文件夹在这之后已更改，Telegram 会拒绝。代码位于 `globalPlugins/_telegramCli.py`。

Telegram 为消息的每个部分各提供一个单元格，例如发送者、被回复的消息、文字和时间。从 Telegram Desktop 7.5.4 开始，每个单元格都有固定的标识符，通过 UIA 的 AutomationId 公开，单元格的名称则是该部分的内容。附加组件只凭 `reply` 单元格识别回复，因此任何界面语言都能找到回复，消息内容、发送者名称或转发来源中的冒号也不会被误认为回复。Telegram 将这个单元格表述为“In reply to {name}: {text}”，没有为名称单独提供单元格，因此以第一个冒号作为名称的结尾：如果名称本身含有冒号，名称会在该处被截断，其余部分会当作原消息的一部分读出。如果翻译没有冒号，类似 Unigram 的方式会保留 Telegram 的读法。类似 LINE MR 的方式会把原消息放在以 `delivery` 单元格内容开头的那一行之前。对于 `左方向键`，附加组件内置了 Telegram 各语言对这句话的翻译，因此只读出名称和内容；如果遇到未知的翻译，则读出整个单元格。无论哪种情况，原消息都不会有任何遗漏。

消息和聊天列表的朗读调整也使用这些标识符，因此不需要从各部分的顺序或措辞猜测。只有“已读”与其他状态共用同一个单元格，但无论状态如何，Telegram 给这个单元格的标签都是“已读”，因此内容与标签相同就代表已读。聊天列表没有这样的标签，附加组件会沿用从消息中学到的词；在遇到已读的消息之前，则通过 Telegram 各语言的翻译识别。导航和播放器命令通过 AutomationId 中的类路径查找目标。菜单项没有标识符，因此 `Enter` 和 `Backspace` 会打开消息的上下文菜单，再通过文字找出“回复”或“编辑”。“回复”会从 `reply` 单元格的标签学习，不足时才使用 Telegram 各语言的翻译；“编辑”没有出现在任何标签中，只能通过翻译查找。

Telegram 没有提供屏幕阅读器模式的属性，但只要此模式启用，每个主窗口顶部就会有一个横幅。横幅没有无障碍名称，因此 `NVDA+Alt+V` 直接在窗口内按类别查找它，不涉及任何翻译文本。隐藏的控件不会出现在 UIA 树中，因此窗口可读取但没有横幅，就表示此模式已禁用。Telegram 的版本取自程序文件。

所有命令都由全局插件拥有，并以限定的所有者解析本附加组件的 app module，避免其他附加组件占用共用的 `appModules/telegram.py` 名额。命令只定义一次，且定义在始终运行的插件中，NVDA 的“输入手势”对话框才会为每个命令保留唯一且可重新指定的条目；每个命令会自行检查前台窗口，并在 Telegram 不在前台时把按键传给该程序。

## 社区与支持

* **Telegram 官方频道**：[tdesktopnvda](https://t.me/tdesktopnvda)
* **Telegram 用户群组**：[tdesktopnvda_group](https://t.me/tdesktopnvda_group)
* **源代码和问题跟踪**：[keyang556/tdesktopnvda](https://github.com/keyang556/tdesktopnvda)
* **开发者联系方式**：[Ken Chang](https://t.me/Keyang556) <lindsay714322@gmail.com>

## 致谢

导航、播放器、回复和编辑命令，以及朗读调整，改写自 Kostya Gladkiy 的 [UnigramPlus](https://github.com/Kostya-Gladkiy/UnigramPlus)。中文以外的语言，以及俄语的部分翻译，取自 UnigramPlus 的译者。Telegram 本身的用词取自其[官方语言文件](https://translations.telegram.org/)。尚未翻译的文字会以英文显示。

## 支持版本

* Telegram Desktop for Windows 7.6 或更高版本。
* NVDA 2024.1 或更高版本。

## 从源代码构建

在此仓库根目录运行：

```powershell
uv run scons
```

生成的 `.nvda-addon` 软件包可通过 NVDA 附加组件商店安装。
