# Telegram 电脑版 NVDA 无障碍附加组件

* 作者：[Ken Chang](https://t.me/Keyang556)
* [Telegram 频道](https://t.me/tdesktopnvda)
* [Telegram 用户群组](https://t.me/tdesktopnvda_group)

## 概述

Telegram 电脑版 NVDA 无障碍附加组件适用于 Windows 版 Telegram Desktop。此附加组件提供直接导航和通话命令，提供三种回复消息的朗读方式，并保留 Telegram 原有的无障碍行为和控件名称。

## 功能

* `Alt+1` 将焦点移到会话列表中已选中的会话；没有选中项目时，则移到第一个会话。
* `Alt+M` 打开 Telegram 主菜单。
* `Alt+2`、`Alt+4` 和 `Alt+D` 分别将焦点移到当前会话的消息列表、侧栏中已选中的会话文件夹，以及消息输入框。
* 在消息上按 `Ctrl+Enter` 会打开其中的链接；如果有多个链接，则列出供选择。只提供网页、电子邮件和 Telegram 链接，消息中的文件路径永远不会被打开。在其他位置（例如消息输入框），`Ctrl+Enter` 会原样交给 Telegram。
* 回复消息有三种朗读方式，可在 NVDA 设置中选择：Telegram 默认，先读出整条原消息再读回复；类似 Unigram，先读出回复的对象，然后只读回复内容；类似 LINE MR，先读回复内容，再读“原消息：”加上原消息的内容。默认为类似 Unigram。除“原消息”之外，都保留 Telegram 本身的用语，因此会跟随 Telegram 的界面语言。
* 在回复消息上按 `左方向键` 会读出原消息的发送者名称和完整内容，与 UnigramPlus 相同，例如“Bob: Meet at 10:30?”。此功能不受所选朗读方式影响。
* 在消息上按 `Enter` 会回复该消息，按 `Backspace` 会编辑该消息。已选择消息时，`Backspace` 仍会按 Telegram 原有的行为删除所选消息。
* Telegram 位于前台时，你在当前会话发送的消息送出后会播放声音；大文件则在上传完成后播放。在“收藏夹”中，Telegram 不提供发送状态，因此消息一出现就播放声音，且不朗读该消息。可在附加组件的设置中关闭。
* 在消息上按 `Ctrl+S` 会保存其中的文件、照片、视频或录音；一条消息有多个文件时会全部保存。在文件上按 `空格键` 会下载该文件，已下载时则在文件夹中显示。两者都使用 Telegram 本身的菜单，不会移动鼠标。在其他消息上、已选择其他消息时，以及其他任何位置，这两个按键都会原样交给 Telegram：`空格键` 仍可播放或暂停语音消息、音乐和圆形视频，消息输入框中的 `Ctrl+S` 也保持 Telegram 原有的功能。
* `Alt+S` 切换语音消息的播放速度并读出新的速度，`Alt+E` 关闭音频播放器，焦点都会留在原处。
* 加入 UnigramPlus 对消息和会话列表的朗读调整，每一项都有各自的设置。省略会话列表内容的项目默认关闭。
* `Alt+Y`、`Alt+N`、`Alt+A` 和 `Alt+V` 分别用于接听通话、拒接或挂断、开关麦克风，以及开关摄像头。每个命令都会用 Telegram 自己的措辞报出所执行的操作，因此会跟随 Telegram 的界面语言。
* `NVDA+Alt+V` 会打开只读窗口，显示 Telegram Desktop 和本附加组件的版本，以及 Telegram 的屏幕阅读器模式是否启用，与 UnigramPlus 相同。按 `Escape` 可关闭窗口。
* 所有命令都会列在 NVDA 的“输入手势”对话框中，归类于“Telegram Desktop Accessibility”，因此可以自行更改或移除默认快捷键。在 Telegram 以外的程序中，按键会原样传给该程序。
* 主菜单的结构性控件（例如个人资料和账号）、未命名的输入栏控件，以及顶栏的建议项，都会获得可用的无障碍标签。Telegram 已提供的真实名称始终保留。
* 当 UnigramPlus 或其他附加组件占用 Telegram 共用的 app module 名额时，会由前台感知的回退机制继续提供这些快捷键和标签，且不会在 Telegram 以外绑定按键。
* 会话和通话控件的识别使用 Telegram 稳定的 UIA 类信息，不使用翻译后的控件名称，因此不受 Telegram 界面语言影响。
* 只公开 Telegram 内部 C++ 类路径的控件不再朗读该路径；Telegram 提供的其他名称不会被替换。

## 使用方法

安装附加组件并按提示重新启动 NVDA 后，即可在 Telegram 主窗口使用这些快捷键，无需额外配置。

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
| **省略会话列表中的“已收到”和“已读”** | 关闭 | 不读出最后一条消息的这两种状态。“未读”、发送中和发送失败仍会读出。 |
| **会话列表中会话类型的朗读位置** | 在会话名称之前 | 在会话名称之前或之后读出群组、频道或机器人等类型，或完全不读出。 |
| **在会话列表中读出已静音的会话** | 开启 | 关闭后不读出会话已静音。 |
| **消息发送后播放声音** | 开启 | 自己在当前会话的消息送出后播放声音。 |
| **进入会话列表和消息列表时省略列表名称** | 关闭 | 焦点进入这两个列表时，直接读出所在的会话或消息。 |

如果 `Alt+1` 找不到会话列表或列表为空，NVDA 会说明原因。如果当前 Telegram 界面没有主菜单，按下 `Alt+M` 时 NVDA 会提示主菜单不可用。找不到对应控件时，通话命令会提示没有来电或当前不在通话中。通话在独立窗口中进行，因此即使 Telegram 主窗口在前台，通话命令仍然可用。

其他导航和播放器命令在找不到目标或没有播放内容时也会提示；消息无法回复或编辑时，`Enter` 和 `Backspace` 会说明。`Alt+4` 需要在侧栏显示会话文件夹。

`NVDA+Alt+V` 显示的是 Telegram 本身的屏幕阅读器模式。Telegram 检测到屏幕阅读器时会启用此模式，并在启用期间于窗口顶部显示横幅。如果 NVDA 正在运行却显示“已禁用”，很可能是之前在 Telegram 中禁用了此模式：请打开 Telegram 的“设置”>“高级”，在屏幕阅读器部分关闭“禁用屏幕阅读器模式”（英文界面为“Disable screen reader mode”）。只有在此模式被禁用时，Telegram 才会显示该选项。“无法判断”表示无法读取 Telegram 主窗口，例如主窗口已最小化到系统托盘。

若要改用其他按键，请打开“NVDA 菜单”>“首选项”>“输入手势”，展开“Telegram Desktop Accessibility”分类，再为任一命令添加或移除手势。

## 将 Telegram 切换为简体中文

1. 打开 Telegram，按下 **Main menu** 按钮。
2. 按 `Tab` 找到 **Settings**，再按 `Enter`。
3. 按 `Tab` 找到 **Language**，再按 `Enter`。
4. 选择 **简体中文**。
5. 找到 **OK** 并按下，完成语言切换。

## 快捷键

> “提供者”一列中，`附加组件` 表示由本附加组件提供的快捷键，`Telegram Desktop` 表示 Telegram Desktop 内置的快捷键。
>
> **提示：**附加组件的快捷键可从“NVDA 菜单”>“首选项”>“输入手势”自行更改。

### 会话

| 快捷键 | 提供者 | 功能 |
|---|---|---|
| **Alt+1** | 附加组件 | 将焦点移到会话列表 |
| **Alt+2** | 附加组件 | 将焦点移到消息列表 |
| **Alt+D** | 附加组件 | 将焦点移到消息输入框 |
| **Ctrl+Enter** | 附加组件 | 打开所选消息中的链接，或从其中的多个链接中选择一个 |
| **左方向键** | 附加组件 | 读出所选回复消息所回复的原消息的发送者和内容 |
| **上 / 下 / Page Up / Page Down** | Telegram Desktop | 在会话内导航 |
| **Shift+滚动** | Telegram Desktop | 加速会话内导航 |
| **上 / 左 / 右 / 下** | Telegram Desktop | 导航建议的贴纸 |
| **左 / 右** | Telegram Desktop | 导航建议的表情符号 |
| **Ctrl+Tab / Ctrl+Page Down / Alt+下** | Telegram Desktop | 移到下一个会话 |
| **Ctrl+Shift+Tab / Ctrl+Page Up / Alt+上** | Telegram Desktop | 移到上一个会话 |
| **Esc** | Telegram Desktop | 退出、返回或取消当前操作 |
| **Ctrl+O** | Telegram Desktop | 发送文件 |

### 通话

| 快捷键 | 提供者 | 功能 |
|---|---|---|
| **Alt+Y** | 附加组件 | 接听来电 |
| **Alt+N** | 附加组件 | 拒接来电，或挂断进行中的通话 |
| **Alt+A** | 附加组件 | 通话中开启或关闭麦克风 |
| **Alt+V** | 附加组件 | 通话中开启或关闭摄像头 |

### 语音消息和音乐

| 快捷键 | 提供者 | 功能 |
|---|---|---|
| **Alt+S** | 附加组件 | 切换语音消息的播放速度 |
| **Alt+E** | 附加组件 | 关闭音频播放器 |

### 文件夹

| 快捷键 | 提供者 | 功能 |
|---|---|---|
| **Alt+4** | 附加组件 | 将焦点移到侧栏中已选中的会话文件夹 |
| **Ctrl+Shift+下** | Telegram Desktop | 移到下一个文件夹 |
| **Ctrl+Shift+上** | Telegram Desktop | 移到上一个文件夹 |
| **Ctrl+1 至 Ctrl+7** | Telegram Desktop | 直接跳到指定文件夹 |
| **Ctrl+8** | Telegram Desktop | 跳到最后一个文件夹 |

### 消息

| 快捷键 | 提供者 | 功能 |
|---|---|---|
| **Enter** | 附加组件 | 回复所选消息 |
| **Backspace** | 附加组件 | 编辑所选消息 |
| **Ctrl+S** | 附加组件 | 保存所选消息中的文件或照片；该消息已被选择时，保存所有选择的消息 |
| **空格键** | 附加组件 | 下载所选消息中的文件，或在文件夹中显示 |
| **空格键** | Telegram Desktop | 播放或暂停所选的语音消息、音乐或圆形视频 |
| **Ctrl+空格键** | Telegram Desktop | 选择焦点所在的消息 |
| **Ctrl+上 / Ctrl+下** | Telegram Desktop | 回复消息 |
| **Ctrl+下 / Esc** | Telegram Desktop | 取消回复 |
| **上** | Telegram Desktop | 编辑最后发送的消息 |
| **Delete** | Telegram Desktop | 删除当前选中的消息 |
| **Ctrl+数字键盘加号 / Ctrl+数字键盘减号** | Telegram Desktop | 放大或缩小图片／视频 |
| **Ctrl+单击名称** | Telegram Desktop | 从内联消息打开机器人资料 |

### 搜索

| 快捷键 | 提供者 | 功能 |
|---|---|---|
| **Ctrl+F** | Telegram Desktop | 搜索当前会话 |
| **Esc** | Telegram Desktop | 退出搜索 |
| **Ctrl+J** | Telegram Desktop | 搜索联系人 |

### 快速分享面板

| 快捷键 | 提供者 | 功能 |
|---|---|---|
| **上 / 下** | Telegram Desktop | 在面板中导航 |
| **Enter** | Telegram Desktop | 选择会话 |
| **Backspace / Delete** | Telegram Desktop | 移除会话 |
| **Ctrl+Enter** | Telegram Desktop | 发送消息 |

### 跳转

| 快捷键 | 提供者 | 功能 |
|---|---|---|
| **Alt+Enter** | Telegram Desktop | 跳到会话底部，或将会话列表滚动到顶部 |
| **Ctrl+0** | Telegram Desktop | 打开“收藏夹” |
| **Ctrl+1 至 Ctrl+5** | Telegram Desktop | 没有文件夹时，直接跳到指定的置顶会话 |
| **Ctrl+9** | Telegram Desktop | 打开“已归档的对话” |

### 窗口

| 快捷键 | 提供者 | 功能 |
|---|---|---|
| **Alt+M** | 附加组件 | 打开主菜单 |
| **NVDA+Alt+V** | 附加组件 | 在只读窗口中打开 Telegram Desktop 和附加组件的版本，以及 Telegram 屏幕阅读器模式的状态 |
| **Ctrl+W / Alt+F4** | Telegram Desktop | 最小化到系统托盘 |
| **Ctrl+Q** | Telegram Desktop | 退出 Telegram |
| **Ctrl+L** | Telegram Desktop | 锁定 Telegram |
| **Ctrl+M** | Telegram Desktop | 最小化 Telegram |

### 选中的文本

| 快捷键 | 提供者 | 功能 |
|---|---|---|
| **Ctrl+B** | Telegram Desktop | 粗体 |
| **Ctrl+I** | Telegram Desktop | 斜体 |
| **Ctrl+K** | Telegram Desktop | 创建链接 |
| **Ctrl+U** | Telegram Desktop | 下划线 |
| **Ctrl+Shift+M** | Telegram Desktop | 等宽文本 |
| **Ctrl+Shift+N** | Telegram Desktop | 清除格式／纯文本 |
| **Ctrl+Shift+P** | Telegram Desktop | 剧透格式 |
| **Ctrl+Shift+X** | Telegram Desktop | 删除线 |
| **Ctrl+Shift+句号** | Telegram Desktop | 引用 |

### 鼠标快捷操作

| 快捷键 | 提供者 | 功能 |
|---|---|---|
| **双击消息** | Telegram Desktop | 回复 |
| **从消息向外拖动** | Telegram Desktop | 选择多条消息 |
| **将鼠标悬停在时间戳上** | Telegram Desktop | 显示消息信息 |
| **将鼠标悬停在投票百分比上** | Telegram Desktop | 显示票数 |
| **将消息拖到列表中的会话** | Telegram Desktop | 将消息转发到该会话 |
| **返回** | Telegram Desktop | 退出“已归档的对话” |
| **上传图片后单击预览** | Telegram Desktop | 编辑媒体 |
| **右键单击“发送”按钮** | Telegram Desktop | 静默发送或定时发送消息 |

## 已知限制

* 一条消息有多个文件或照片时，`Ctrl+S` 会全部保存，目前还无法只下载其中一个，例如五个文件中的第三个。只需要第一个文件时，请在消息上按 `应用程序键` 或 `Shift+F10` 打开菜单，再选择“另存为”；此方式适用于新版聊天界面（Telegram Desktop 从 7.3.4 开始默认使用），但不适用于照片。`空格键` 会在文件夹中显示第一个文件；第一个文件尚未下载时，则会全部下载。
* 附加组件无法在 Telegram 内打开照片、视频或文档，因为 Telegram 没有提供用键盘打开的方式。请先保存或在文件夹中显示，再从该处打开。
* 在 Telegram 的经典聊天界面中，`空格键` 不会处理文件，因为该界面的菜单无法得知文件是否已下载。`Ctrl+S` 在两种界面中都能使用。

## 实现方式

Telegram Desktop 修补后的 Qt 无障碍提供程序会通过 UIA 公开 RTTI 类名。附加组件使用 `Dialogs::InnerWidget` 识别会话列表，因此无需匹配本地化后的无障碍名称。主菜单命令则通过 UIA 坐标命中测试在左上角查找 Telegram 原生的按钮，同时支持 `Dialogs::Widget` 和文件夹侧栏两种布局，必要时再回退到既有的提供程序端子树查询。

Telegram 的通话面板把每个控件都创建为 `Ui::CallButton`，从左到右依次是共享屏幕、摄像头、取消或拒接、接听或挂断、麦克风、添加成员。其中只有摄像头和麦克风带有设备选择的角落按钮，因此附加组件通过该角落按钮识别这两者，其余则按它们在这一排中的位置识别。查找控件时完全不读取翻译后的名称；只有在报出操作时才读取名称，因为每个按钮的名称就是按下后会执行的操作。

Telegram 为消息的每个部分各提供一个单元格，例如发送者、被回复的消息、文字和时间。从 Telegram Desktop 7.5.4 开始，每个单元格都有固定的标识符，通过 UIA 的 AutomationId 公开，单元格的名称则是该部分的内容。附加组件只凭 `reply` 单元格识别回复，因此任何界面语言都能找到回复，消息内容、发送者名称或转发来源中的冒号也不会被误认为回复。Telegram 将这个单元格表述为“In reply to {name}: {text}”，没有为名称单独提供单元格，因此以第一个冒号作为名称的结尾：如果名称本身含有冒号，名称会在该处被截断，其余部分会当作原消息的一部分读出。如果翻译没有冒号，类似 Unigram 的方式会保留 Telegram 的读法。类似 LINE MR 的方式会把原消息放在以 `delivery` 单元格内容开头的那一行之前。对于 `左方向键`，附加组件内置了 Telegram 各语言对这句话的翻译，因此只读出名称和内容；如果遇到未知的翻译，则读出整个单元格。无论哪种情况，原消息都不会有任何遗漏。

消息和会话列表的朗读调整也使用这些标识符，因此不需要从各部分的顺序或措辞猜测。只有“已读”与其他状态共用同一个单元格，但无论状态如何，Telegram 给这个单元格的标签都是“已读”，因此内容与标签相同就代表已读。会话列表没有这样的标签，附加组件会沿用从消息中学到的词；在遇到已读的消息之前，则通过 Telegram 各语言的翻译识别。导航和播放器命令通过 AutomationId 中的类路径查找目标。菜单项没有标识符，因此 `Enter` 和 `Backspace` 会打开消息的上下文菜单，再通过文字找出“回复”或“编辑”。“回复”会从 `reply` 单元格的标签学习，不足时才使用 Telegram 各语言的翻译；“编辑”没有出现在任何标签中，只能通过翻译查找。

Telegram 没有提供屏幕阅读器模式的属性，但只要此模式启用，每个主窗口顶部就会有一个横幅。横幅没有无障碍名称，因此 `NVDA+Alt+V` 直接在窗口内按类别查找它，不涉及任何翻译文本。隐藏的控件不会出现在 UIA 树中，因此窗口可读取但没有横幅，就表示此模式已禁用。Telegram 的版本取自程序文件。

所有命令都由全局插件拥有，并以限定的所有者解析本附加组件的 app module，避免其他附加组件占用共用的 `appModules/telegram.py` 名额。命令只定义一次，且定义在始终运行的插件中，NVDA 的“输入手势”对话框才会为每个命令保留唯一且可重新指定的条目；每个命令会自行检查前台窗口，并在 Telegram 不在前台时把按键传给该程序。

## 社区与支持

* **Telegram 官方频道**：[tdesktopnvda](https://t.me/tdesktopnvda)
* **Telegram 用户群组**：[tdesktopnvda_group](https://t.me/tdesktopnvda_group)
* **源代码和问题跟踪**：[keyang556/tdesktopnvda](https://github.com/keyang556/tdesktopnvda)
* **开发者联系方式**：[Ken Chang](https://t.me/Keyang556) <lindsay714322@gmail.com>

## 致谢

导航、播放器、回复和编辑命令，以及朗读调整，改写自 Kostya Gladkiy 的 [UnigramPlus](https://github.com/Kostya-Gladkiy/UnigramPlus)。中文以外的语言，以及俄语的部分翻译，取自 UnigramPlus 的译者；尚未翻译的文字会以英文显示。

## 支持版本

* Telegram Desktop for Windows 7.5.4 或更高版本。
* NVDA 2024.1 或更高版本。

## 从源代码构建

在此仓库根目录运行：

```powershell
uv run scons
```

生成的 `.nvda-addon` 软件包可通过 NVDA 附加组件商店安装。
