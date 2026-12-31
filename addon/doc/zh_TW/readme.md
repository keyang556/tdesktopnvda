# Telegram 電腦版 NVDA 無障礙附加元件

* 作者：[Ken Chang](https://t.me/Keyang556)
* [Telegram 頻道](https://t.me/tdesktopnvda)
* [Telegram 使用者群組](https://t.me/tdesktopnvda_group)

## 概述

Telegram 電腦版 NVDA 無障礙附加元件適用於 Windows 版 Telegram Desktop。此附加元件提供直接導覽指令與掛斷通話的快速鍵，可透過 Telegram 官方命令列介面控制 Telegram，提供三種回覆訊息的朗讀方式，並保留 Telegram 原有的無障礙行為與控制項名稱。

## 功能

* `Alt+1` 將焦點移至聊天室清單中已選取的聊天室；沒有選取項目時，則移至第一個聊天室。
* `Alt+M` 開啟 Telegram 主選單。
* `Alt+2`、`Alt+4` 與 `Alt+D` 分別將焦點移至目前聊天室的訊息清單、側欄中已選取的聊天室資料夾，以及訊息輸入框。
* 在訊息上按 `Ctrl+Enter` 會開啟其中的連結；若有多個連結，則列出供選擇。只提供網頁、電子郵件和 Telegram 連結，訊息中的檔案路徑永遠不會被開啟。在其他位置（例如訊息輸入框），`Ctrl+Enter` 會原樣交給 Telegram。
* 回覆訊息有三種朗讀方式，可在 NVDA 設定中選擇：Telegram 預設，先讀出整則原始訊息再讀回覆；類似 Unigram，先讀出回覆的對象，接著只讀回覆內容；類似 LINE MR，先讀回覆內容，再讀「原始訊息：」加上原始訊息的內容。預設為類似 Unigram。除了「原始訊息」之外，都保留 Telegram 本身的用語，因此會跟隨 Telegram 的介面語言。
* 在回覆訊息上按 `左方向鍵` 會讀出原始訊息的傳送者名稱與完整內容，與 UnigramPlus 相同，例如「Bob: Meet at 10:30?」。此功能不受所選朗讀方式影響。
* 在訊息上按 `Enter` 會回覆該訊息，按 `Backspace` 會編輯該訊息。已選取訊息時，`Backspace` 仍會依 Telegram 原本的行為刪除選取的訊息。
* Telegram 位於前景時，目前聊天室收到的新訊息會自動朗讀，自己的訊息則不朗讀。可在附加元件的設定中關閉。
* Telegram 位於前景時，你在目前聊天室傳送的訊息送出後會播放音效；大型檔案則在上傳完成後播放。在「我的收藏」中，Telegram 不會提供傳送狀態，因此訊息一出現就播放音效，且不朗讀該訊息。可在附加元件的設定中關閉。
* 在訊息上按 `Ctrl+S` 會儲存其中的檔案、照片、影片或錄音；一則訊息有多個檔案時會全部儲存。在檔案上按 `空白鍵` 會下載該檔案，已下載時則在資料夾中顯示。兩者都使用 Telegram 本身的選單，不會移動滑鼠。在其他訊息上、已選取其他訊息時，以及其他任何位置，這兩個按鍵都會原樣交給 Telegram：`空白鍵` 仍可播放或暫停語音訊息、音樂與視訊訊息，訊息輸入框中的 `Ctrl+S` 也維持 Telegram 原本的功能。
* `Alt+S` 切換語音訊息的播放速度並讀出新的速度，`Alt+E` 關閉音訊播放器，焦點都會留在原處。
* 加入 UnigramPlus 對訊息與聊天室清單的朗讀調整，每一項都有各自的設定。省略聊天室清單內容的項目預設為關閉。
* `Alt+N` 可拒接來電或掛斷通話，在 Telegram 主視窗中也能使用，並以 Telegram 本身的用語報出所執行的動作。Telegram Desktop 從 7.6 開始為其他通話功能提供官方快速鍵，因此附加元件不再提供：`Enter` 接聽、`Ctrl+Shift+I` 開啟或關閉麥克風、`Ctrl+Shift+O` 開啟或關閉攝影機。
* `NVDA+Alt+C` 會列出透過 Telegram 官方命令列介面控制 Telegram 的指令，包括通知、連線、代理伺服器、主題、聊天室資料夾與更新。第一次使用時，附加元件會引導你完成 Telegram 要求的授權。
* `NVDA+Alt+V` 會開啟唯讀視窗，顯示 Telegram Desktop 與本附加元件的版本，以及 Telegram 的螢幕閱讀器模式是否啟用，與 UnigramPlus 相同。按 `Escape` 可關閉視窗。
* 所有指令都會列在 NVDA 的「輸入手勢」對話方塊中，歸類於「Telegram Desktop Accessibility」，因此可以自行變更或移除預設快速鍵。在 Telegram 以外的程式，按鍵會原封不動地傳給該程式。
* 主選單的結構性控制項（例如個人資料與帳號）、未命名的輸入列控制項，以及頂端列的建議項目，都會取得可用的無障礙標籤。Telegram 已提供的真實名稱一律保留。
* 當 UnigramPlus 或其他附加元件搶到 Telegram 共用的 app module 名額時，會由前景偵測的備援機制繼續提供這些快速鍵與標籤，且不會在 Telegram 以外綁定按鍵。
* 聊天室與通話控制項的識別使用 Telegram 穩定的 UIA 類別資訊，不使用翻譯後的控制項名稱，因此不受 Telegram 介面語言影響。
* 只公開 Telegram 內部 C++ 類別路徑的控制項不再朗讀該路徑；Telegram 提供的其他名稱不會被取代。

## 使用方式

安裝附加元件並依提示重新啟動 NVDA 後，即可在 Telegram 主視窗使用這些快速鍵，不需要另外設定。只有 `NVDA+Alt+C` 的指令需要 Telegram 的授權，請參閱「從附加元件控制 Telegram」。

要選擇回覆的朗讀方式，請開啟「NVDA 功能表」>「偏好設定」>「設定」，選擇「Telegram 電腦版無障礙支援」類別，再從「回覆的朗讀方式」中選擇。以 Alice 用「Sounds good」回覆 Bob 的「Meet at 10:30?」為例：

| 選項 | 朗讀內容 |
|---|---|
| **Telegram 預設（不更改）** | Alice，In reply to Bob: Meet at 10:30?，Sounds good，Received at 2:55 PM |
| **類似 Unigram：只讀回覆內容**（預設） | Alice，In reply to Bob，Sounds good，Received at 2:55 PM |
| **類似 LINE MR：先讀回覆內容，再讀原始訊息** | Alice，In reply to Bob，Sounds good，原始訊息：Meet at 10:30?，Received at 2:55 PM |

`左方向鍵` 不受此設定影響。在不是回覆的訊息上按 `左方向鍵`，NVDA 會提示這則訊息不是回覆。在其他位置（例如訊息輸入框），`左方向鍵` 的功能與平常相同。

同一個類別中還有以下設定：

| 設定 | 預設 | 作用 |
|---|---|---|
| **讀出傳送者名稱** | 所有訊息 | 選擇在自己的訊息、收到的訊息、兩者或都不讀出傳送者。群組成員的名稱一律會讀出。 |
| **自己的訊息以「您」取代「我」** | 開啟 | 取代 Telegram 對自己訊息的傳送者用語。 |
| **省略訊息中的「已讀」** | 開啟 | 不讀出自己訊息的「已讀」。「未讀」仍會最先讀出。 |
| **先讀訊息文字，再讀媒體資訊** | 關閉 | 先讀圖片、影片或檔案的說明文字，再讀類型、名稱與大小。 |
| **省略聊天室清單中的「已接收」和「已讀」** | 關閉 | 不讀出最後一則訊息的這兩種狀態。「未讀」、傳送中與傳送失敗仍會讀出。 |
| **聊天室清單中聊天室類型的朗讀位置** | 在聊天室名稱之前 | 在聊天室名稱之前或之後讀出群組、頻道或機器人等類型，或完全不讀出。 |
| **在聊天室清單中讀出已靜音的聊天室** | 開啟 | 關閉後不讀出聊天室已靜音。 |
| **目前聊天室收到新訊息時自動朗讀** | 開啟 | Telegram 位於前景時，自動朗讀目前聊天室中他人傳來的訊息。 |
| **訊息傳送後播放音效** | 開啟 | 自己在目前聊天室的訊息送出後播放音效。 |
| **進入聊天室清單和訊息清單時省略清單名稱** | 關閉 | 焦點進入這兩個清單時，直接讀出所在的聊天室或訊息。 |

如果 `Alt+1` 找不到聊天室清單或清單是空的，NVDA 會說明原因。如果目前的 Telegram 畫面沒有主選單，按下 `Alt+M` 時 NVDA 會提示主選單無法使用。找不到對應的按鈕時，`Alt+N` 會提示目前未在通話中。通話會在獨立視窗中進行，因此即使 Telegram 主視窗在前景，`Alt+N` 仍然可用。Telegram 本身的通話快速鍵只在通話視窗中有效；有來電時，Telegram 會將該視窗帶到前景。

其他導覽與播放器指令在找不到目標或沒有播放內容時也會提示；訊息無法回覆或編輯時，`Enter` 與 `Backspace` 會說明。`Alt+4` 需要在側欄顯示聊天室資料夾。

`NVDA+Alt+V` 顯示的是 Telegram 本身的螢幕閱讀器模式。Telegram 偵測到螢幕閱讀器時會啟用此模式，並在啟用期間於視窗頂端顯示橫幅。如果 NVDA 執行中卻顯示「已停用」，很可能是先前在 Telegram 中停用了此模式：請開啟 Telegram 的「設定」>「進階」，在「螢幕閱讀器」區段關閉「停用螢幕閱讀器」（英文介面為「Disable screen reader mode」）。只有在此模式被停用時，Telegram 才會顯示該選項。「無法判斷」表示無法讀取 Telegram 主視窗，例如主視窗已縮小到系統匣。

若要改用其他按鍵，請開啟「NVDA 功能表」>「偏好設定」>「輸入手勢」，展開「Telegram Desktop Accessibility」分類，再為任一指令新增或移除手勢。

## 將 Telegram 切換為繁體中文

1. 開啟 Telegram，按下 **Main menu** 按鈕。
2. 按 `Tab` 找到 **Settings**，再按 `Enter`。
3. 按 `Tab` 找到 **Language**，再按 `Enter`。
4. 選擇 **繁體中文**。
5. 找到 **OK** 並按下，完成語言切換。

## 從附加元件控制 Telegram

Telegram Desktop 7.6 加入了官方命令列介面（CLI），讓其他程式可以控制執行中的 Telegram。附加元件整合了其中日常用得到的所有功能，不需要開啟命令提示字元。在 Telegram 中按 `NVDA+Alt+C`，再從清單中選擇：

| 指令 | 作用 |
|---|---|
| **開啟或關閉通知** | 開啟或關閉 Telegram 的桌面通知與音效。 |
| **通知狀態** | 讀出通知、音效與閃爍工作列圖示是否啟用。 |
| **連線狀態** | 讀出 Telegram 是否已連線，以及是否使用代理伺服器。 |
| **開啟或關閉代理伺服器** | 完成後讀出目前使用的代理伺服器。 |
| **切換至下一個代理伺服器** | 完成後讀出目前使用的代理伺服器。 |
| **使用系統 Proxy 設定** | 使用 Windows 中設定的代理伺服器。 |
| **代理伺服器** | 列出已儲存的代理伺服器，可使用、檢查或移除其中一個、檢查全部，或以連結新增。檢查時會讀出每個代理伺服器的回應時間。 |
| **目前的主題** | 讀出主題名稱，以及夜間模式是否啟用。 |
| **從檔案套用主題** | 選擇 `.tdesktop-theme` 或 `.tdesktop-palette` 檔案。 |
| **恢復預設主題** | |
| **聊天室分類** | 列出聊天室資料夾，可查看內容、重新命名、變更圖示或顏色、移動位置，並可得知此帳號最多能有幾個資料夾。有多個帳號時，會先以資料夾名稱讓你選擇帳號。此方式無法建立或刪除資料夾。變更顏色，以及將其他資料夾移到「全部」之前，需要 Telegram Premium。 |
| **檢查 Telegram 更新** | 讀出更新已就緒、正在下載，或已是最新版本。 |
| **開啟 Telegram 設定** | 不需要授權。 |
| **如何允許這些指令** | 再次顯示授權說明。 |

大部分變更完成後，Telegram 會在幾秒內提供復原：在 Telegram 中按 `Ctrl+Z` 即可。

### 第一次使用時的授權

在你同意之前，Telegram 不會讓其他程式控制它。第一次使用時，附加元件會引導你完成授權：

1. 選擇任一指令，附加元件會先說明這項授權。在你選擇「繼續」之前，不會傳送任何內容給 Telegram。
2. Telegram 會顯示名為「Local automation」的方塊，其中有 **Enable**（啟用）、**Cancel**（取消）和 **Not sure**（不確定）三個按鈕。不論介面語言為何，按鈕都是英文，而且每次順序都不同，請聽清楚再按。按 `Tab` 直到聽見「Enable」，再按 `Enter`。
3. Telegram 會再確認一次，請再次選擇 **Enable**。
4. 再執行一次剛才的指令。之後 Telegram 就不會再詢問。

Telegram 刻意打亂按鈕的順序，確保只有使用者本人能按下，因此附加元件不會替你按。如果按到其他按鈕，再執行一次指令，Telegram 就會重新詢問。

> **同意之前請注意：**這項授權不只給本附加元件。同意後，任何以你的使用者帳戶執行的程式都能控制 Telegram：變更代理伺服器、主題與通知、鎖定 Telegram、編輯聊天室資料夾，以及讀取聊天室 ID 與視窗標題。Telegram Desktop 7.6 沒有提供撤銷這項授權的設定。如果不希望如此，請選擇「取消」，附加元件的其他功能都不需要這項授權。

### 指令無法使用時

* 「Telegram 已鎖定」：請先輸入 Telegram 的密碼。
* 「無法連線至 Telegram」：以 `-workdir` 指定資料夾啟動的 Telegram，附加元件會自動找到該資料夾，但不支援相對路徑。請在啟動 Telegram 的捷徑中使用完整路徑。
* 「此 Telegram 安裝版本無法由附加元件控制」：其他程式無法啟動 Telegram 的程式檔。
* 「此 Telegram 安裝版本不會自行更新」：更新由商店或套件管理員提供。

清單中沒有列入 Telegram 命令列的其他選項：`--quit` 等同於 `Ctrl+Q`，以 JSON 變更資料夾的選項供指令碼使用，其餘只在 Telegram 啟動時有作用。執行 `Telegram.exe --help` 可查看全部說明。

## 快速鍵

> 「提供者」欄中，`附加元件` 表示由本附加元件提供的快速鍵，`Telegram Desktop` 表示 Telegram Desktop 內建的快速鍵。
>
> **提示：**附加元件的快速鍵可從「NVDA 功能表」>「偏好設定」>「輸入手勢」自行變更。
>
> 表格列出的是 Telegram Desktop 7.6 for Windows 的預設快速鍵。

### 視窗

| 快速鍵 | 提供者 | 功能 |
|---|---|---|
| **Alt+M** | 附加元件 | 開啟主選單 |
| **NVDA+Alt+C** | 附加元件 | 開啟 Telegram 控制指令清單 |
| **NVDA+Alt+V** | 附加元件 | 在唯讀視窗中開啟 Telegram Desktop 與附加元件的版本，以及 Telegram 螢幕閱讀器模式的狀態 |
| **Shift+問號** | Telegram Desktop | 在文字輸入框以外，顯示 Telegram 本身的「快速鍵與手勢」清單 |
| **Ctrl+W / Ctrl+F4** | Telegram Desktop | 關閉視窗；若 Telegram 設定為保留在系統匣，主視窗會縮小至系統匣 |
| **Ctrl+Shift+W** | Telegram Desktop | 關閉其他視窗 |
| **Ctrl+Shift+T** | Telegram Desktop | 重新開啟已關閉的視窗 |
| **Ctrl+M** | Telegram Desktop | 最小化視窗 |
| **Ctrl+L** | Telegram Desktop | 鎖定 Telegram（需已設定密碼） |
| **Ctrl+Q** | Telegram Desktop | 結束 Telegram |
| **Ctrl+Z** | Telegram Desktop | 在 Telegram 顯示「復原」提示時，復原上一個動作，例如變更代理伺服器或主題 |
| **Esc** | Telegram Desktop | 離開、返回或取消目前動作 |

### 聊天室

| 快速鍵 | 提供者 | 功能 |
|---|---|---|
| **Alt+1** | 附加元件 | 將焦點移至聊天室清單 |
| **上 / 下 / Page Up / Page Down / Home / End** | Telegram Desktop | 在聊天室清單中移動 |
| **Enter** | Telegram Desktop | 開啟聊天室 |
| **Ctrl+Page Down / Alt+下** | Telegram Desktop | 移至下一個聊天室 |
| **Ctrl+Page Up / Alt+上** | Telegram Desktop | 移至上一個聊天室 |
| **Ctrl+Alt+Home / Ctrl+Alt+End** | Telegram Desktop | 移至第一個或最後一個聊天室 |
| **Ctrl+Tab / Ctrl+Shift+Tab** | Telegram Desktop | 快速切換聊天，在最近的聊天室之間選擇；放開 Ctrl 即開啟所選的聊天室 |
| **Ctrl+1 至 Ctrl+8** | Telegram Desktop | 沒有資料夾時，依編號開啟置頂聊天室 |
| **Ctrl+0** | Telegram Desktop | 開啟「我的收藏」 |
| **Ctrl+9** | Telegram Desktop | 開啟「封存的聊天」 |
| **Ctrl+J** | Telegram Desktop | 開啟聯絡人 |
| **Ctrl+R** | Telegram Desktop | 在聊天室清單中，將聊天室標示為已讀 |
| **Ctrl+反斜線** | Telegram Desktop | 開啟聊天室選單 |
| **Ctrl+右方括號** | Telegram Desktop | 預覽聊天室 |
| **Shift+空白鍵** | Telegram Desktop | 在清單中選取聊天室；之後以空白鍵選取或取消選取其他聊天室 |

### 資料夾

| 快速鍵 | 提供者 | 功能 |
|---|---|---|
| **Alt+4** | 附加元件 | 將焦點移至側欄中已選取的聊天室資料夾 |
| **上 / 下 / Home / End** | Telegram Desktop | 在側欄中移動；按 Enter 開啟資料夾 |
| **Ctrl+Shift+下** | Telegram Desktop | 移至下一個資料夾 |
| **Ctrl+Shift+上** | Telegram Desktop | 移至上一個資料夾 |
| **Ctrl+1** | Telegram Desktop | 開啟「全部」（所有聊天室） |
| **Ctrl+2 至 Ctrl+7** | Telegram Desktop | 依編號開啟資料夾 |
| **Ctrl+8** | Telegram Desktop | 開啟最後一個資料夾 |

### 訊息

Telegram Desktop 對焦點所在訊息的按鍵，在其螢幕閱讀器模式中有效。

| 快速鍵 | 提供者 | 功能 |
|---|---|---|
| **Alt+2** | 附加元件 | 將焦點移至訊息清單 |
| **Enter** | 附加元件 | 回覆所選訊息 |
| **Backspace** | 附加元件 | 編輯所選訊息 |
| **Ctrl+Enter** | 附加元件 | 開啟所選訊息中的連結，或從其中的多個連結中選擇一個 |
| **左方向鍵** | 附加元件 | 讀出所選回覆訊息所回覆的原始訊息的傳送者與內容 |
| **Ctrl+S** | 附加元件 | 儲存所選訊息中的檔案或照片；該訊息已被選取時，儲存所有選取的訊息 |
| **空白鍵** | 附加元件 | 下載所選訊息中的檔案，或在資料夾中顯示 |
| **空白鍵** | Telegram Desktop | 播放或暫停所選的語音訊息、音樂或視訊訊息；已選取訊息時，則選取或取消選取焦點所在的訊息 |
| **上 / 下 / Page Up / Page Down / Home / End** | Telegram Desktop | 在訊息清單中移動 |
| **Ctrl+空白鍵** | Telegram Desktop | 選取焦點所在的訊息 |
| **Shift+上 / Shift+下** | Telegram Desktop | 延伸訊息的選取範圍 |
| **Ctrl+C** | Telegram Desktop | 複製選取的訊息或文字 |
| **Delete / Backspace** | Telegram Desktop | 刪除選取的訊息 |
| **Esc** | Telegram Desktop | 取消選取 |
| **Shift+左 / Shift+右** | Telegram Desktop | 延伸以滑鼠選取的文字；加上 Alt 以單字為單位，改用 Home 或 End 則延伸至開頭或結尾 |

### 撰寫訊息

| 快速鍵 | 提供者 | 功能 |
|---|---|---|
| **Alt+D** | 附加元件 | 將焦點移至訊息輸入框 |
| **Enter / Ctrl+Enter** | Telegram Desktop | 傳送訊息，依 Telegram 設定中的選擇而定 |
| **上** | Telegram Desktop | 輸入框為空時，編輯最後傳送的訊息 |
| **Ctrl+上 / Ctrl+下** | Telegram Desktop | 回覆上一則或下一則訊息；超過最後一則時取消回覆 |
| **Ctrl+O** | Telegram Desktop | 附加檔案 |
| **Ctrl+Shift+V** | Telegram Desktop | 以純文字貼上 |
| **Ctrl+S** | Telegram Desktop | 暫存或還原訊息 |
| **Ctrl+R** | Telegram Desktop | 在聊天室中錄製語音訊息 |
| **上 / 下 / 左 / 右** | Telegram Desktop | 在建議的表情符號、貼圖、名稱與指令中移動；按 Enter 選擇 |

### 選取的文字

| 快速鍵 | 提供者 | 功能 |
|---|---|---|
| **Ctrl+B** | Telegram Desktop | 粗體 |
| **Ctrl+I** | Telegram Desktop | 斜體 |
| **Ctrl+U** | Telegram Desktop | 底線 |
| **Ctrl+Shift+X** | Telegram Desktop | 刪除線 |
| **Ctrl+Shift+M** | Telegram Desktop | 等寬字 |
| **Ctrl+Shift+句點** | Telegram Desktop | 引用 |
| **Ctrl+Shift+P** | Telegram Desktop | 防劇透 |
| **Ctrl+K** | Telegram Desktop | 建立或編輯連結 |
| **Ctrl+Shift+D** | Telegram Desktop | 插入日期 |
| **Ctrl+Shift+N** | Telegram Desktop | 清除格式／純文字 |

### 通話

開關麥克風、開關攝影機、接聽與拒接需在通話視窗位於前景時使用。Telegram Desktop 沒有掛斷通話的快速鍵，因此由附加元件提供，且在主視窗中也能使用。

| 快速鍵 | 提供者 | 功能 |
|---|---|---|
| **Ctrl+Shift+K** | Telegram Desktop | 在目前聊天室中撥打通話 |
| **Enter** | Telegram Desktop | 接聽來電，或開始等待確認的通話 |
| **Esc** | Telegram Desktop | 拒接來電，或離開全螢幕 |
| **Ctrl+Shift+I** | Telegram Desktop | 開啟或關閉麥克風 |
| **Ctrl+Shift+O** | Telegram Desktop | 開啟或關閉攝影機 |
| **Alt+N** | 附加元件 | 拒接來電，或掛斷進行中的通話 |

### 語音訊息與音樂

| 快速鍵 | 提供者 | 功能 |
|---|---|---|
| **Alt+S** | 附加元件 | 切換語音訊息的播放速度 |
| **Alt+E** | 附加元件 | 關閉音訊播放器 |
| **多媒體鍵** | Telegram Desktop | 播放、暫停、停止、上一首、下一首 |

### 搜尋

| 快速鍵 | 提供者 | 功能 |
|---|---|---|
| **Ctrl+F** | Telegram Desktop | 搜尋目前聊天室；沒有開啟聊天室時，搜尋所有聊天室 |
| **F3 / Shift+F3** | Telegram Desktop | 移至聊天室中的下一個或上一個結果 |
| **Esc** | Telegram Desktop | 離開搜尋 |

### 快速分享面板

| 快速鍵 | 提供者 | 功能 |
|---|---|---|
| **上 / 下 / Page Up / Page Down** | Telegram Desktop | 在面板中導覽 |
| **Enter** | Telegram Desktop | 選擇聊天室 |
| **Backspace / Delete** | Telegram Desktop | 移除聊天室 |
| **Ctrl+Enter** | Telegram Desktop | 傳送訊息 |

### 媒體瀏覽器

| 快速鍵 | 提供者 | 功能 |
|---|---|---|
| **空白鍵 / Enter / K** | Telegram Desktop | 播放或暫停影片 |
| **按住空白鍵** | Telegram Desktop | 以兩倍速播放 |
| **左 / 右** | Telegram Desktop | 上一個或下一個媒體；全螢幕時為快退或快進 |
| **J / L** | Telegram Desktop | 快退或快進 |
| **逗號 / 句點** | Telegram Desktop | 暫停時逐幀瀏覽：上一幀或下一幀 |
| **Alt+左 / Alt+右** | Telegram Desktop | 上一章或下一章 |
| **0 至 9** | Telegram Desktop | 全螢幕時跳至影片的 0% 至 90% 處 |
| **Ctrl+F / Ctrl+Enter / Alt+Enter** | Telegram Desktop | 開啟或關閉全螢幕 |
| **H / V** | Telegram Desktop | 水平或垂直翻轉 |
| **Ctrl+加號 / Ctrl+減號** | Telegram Desktop | 放大或縮小 |
| **Ctrl+0** | Telegram Desktop | 重設縮放 |
| **Ctrl+S** | Telegram Desktop | 儲存媒體 |
| **Ctrl+C** | Telegram Desktop | 複製媒體 |
| **Esc** | Telegram Desktop | 離開全螢幕，或關閉媒體瀏覽器 |

### 即時瀏覽

| 快速鍵 | 提供者 | 功能 |
|---|---|---|
| **Ctrl+加號 / Ctrl+減號** | Telegram Desktop | 縮放頁面 |
| **Ctrl+0** | Telegram Desktop | 重設縮放 |
| **Ctrl+F** | Telegram Desktop | 搜尋頁面 |
| **Esc** | Telegram Desktop | 關閉即時瀏覽 |

### 照片編輯器

| 快速鍵 | 提供者 | 功能 |
|---|---|---|
| **Shift+問號** | Telegram Desktop | 顯示編輯器本身的快速鍵清單 |
| **Ctrl+Z / Ctrl+Shift+Z** | Telegram Desktop | 復原或重做 |
| **Ctrl+V** | Telegram Desktop | 貼上圖片、貼圖、檔案或連結 |
| **Ctrl+D** | Telegram Desktop | 製作所選物件的複本 |
| **Ctrl+S** | Telegram Desktop | 水平翻轉所選物件 |
| **Ctrl+右方括號 / Ctrl+左方括號** | Telegram Desktop | 將所選物件上移或下移一層 |
| **Delete** | Telegram Desktop | 刪除所選物件 |

### 滑鼠快捷操作

| 快速鍵 | 提供者 | 功能 |
|---|---|---|
| **雙擊訊息** | Telegram Desktop | 回覆或傳送反應，依 Telegram 設定中的選擇而定 |
| **Ctrl+點擊聊天室** | Telegram Desktop | 在新視窗中開啟聊天室 |
| **Alt+點擊聊天室** | Telegram Desktop | 預覽聊天室 |
| **Ctrl+點擊名稱** | Telegram Desktop | 從行內訊息開啟機器人個人檔案 |
| **Shift+捲動 / Ctrl+捲動** | Telegram Desktop | 加速聊天室內導覽 |
| **Alt+拖曳** | Telegram Desktop | 選取文字而非開啟連結 |
| **中鍵拖曳** | Telegram Desktop | 自動捲動聊天室 |
| **從訊息向外拖曳** | Telegram Desktop | 選取多則訊息 |
| **將滑鼠停在時間戳記上** | Telegram Desktop | 顯示訊息資訊 |
| **將滑鼠停在投票百分比上** | Telegram Desktop | 顯示票數 |
| **將訊息拖曳至清單中的聊天室** | Telegram Desktop | 將訊息轉傳到該聊天室 |
| **返回** | Telegram Desktop | 離開「封存的聊天」 |
| **上傳圖片後點擊預覽** | Telegram Desktop | 編輯媒體 |
| **在「傳送」按鈕上點擊滑鼠右鍵** | Telegram Desktop | 無聲傳送或預約訊息 |

### 沒有預設按鍵的指令

Telegram Desktop 還有一些沒有預設按鍵的指令：開啟第一至第六個帳號、傳送、無聲傳送、預約訊息、將 AI 風格套用至文字、開啟文章編輯器、開啟或關閉連結預覽、切換影片全螢幕、開啟預約的訊息、封存聊天室、錄製視訊訊息，以及開啟群組的「最近的操作」。可在 Telegram 的「設定」>「聊天室設定」>「鍵盤快速鍵」（英文介面為 Settings > Chat Settings > Keyboard shortcuts）中指定按鍵，也可以變更該處列出的其他按鍵。

附加元件沒有預設按鍵的指令包括：開啟或關閉 Telegram 通知、報告連線狀態、開啟或關閉代理伺服器，以及切換至下一個代理伺服器。可在 NVDA 的「輸入手勢」對話方塊中指定按鍵。

## 已知限制

* 一則訊息有多個檔案或照片時，`Ctrl+S` 會全部儲存，目前還無法只下載其中一個，例如五個檔案中的第三個。只需要第一個檔案時，請在訊息上按 `應用程式鍵` 或 `Shift+F10` 開啟選單，再選擇「另存新檔」；此方式適用於新版聊天介面（Telegram Desktop 從 7.3.4 開始預設使用），但不適用於照片。`空白鍵` 會在資料夾中顯示第一個檔案；第一個檔案尚未下載時，則會全部下載。
* 附加元件無法在 Telegram 內開啟照片、影片或文件，因為 Telegram 沒有提供以鍵盤開啟的方式。請先儲存或在資料夾中顯示，再從該處開啟。
* 在 Telegram 的傳統聊天介面中，`空白鍵` 不會處理檔案，因為該介面的選單無法得知檔案是否已下載。`Ctrl+S` 在兩種介面中都能使用。

## 實作方式

Telegram Desktop 修補過的 Qt 無障礙提供者會透過 UIA 公開 RTTI 類別名稱。附加元件以 `Dialogs::InnerWidget` 識別聊天室清單，因此不需要比對在地化後的無障礙名稱。主選單指令則以 UIA 座標命中測試在左上角尋找 Telegram 原生的按鈕，同時支援 `Dialogs::Widget` 與資料夾側欄兩種版面，必要時再回到既有的提供者端子樹查詢。

Telegram 的通話面板把每個控制項都建立成 `Ui::CallButton`，由左至右排列為分享畫面、攝影機、取消或拒接、接聽或掛斷、麥克風、加入成員。其中只有攝影機與麥克風帶有裝置選擇的角落按鈕，因此附加元件以該角落按鈕辨識這兩者，拒接與掛斷按鈕則依它們在這一排中的位置辨識。尋找控制項時完全不讀取翻譯後的名稱；只有在報出動作時才讀取名稱，因為每個按鈕的名稱就是按下後會執行的動作。

`NVDA+Alt+C` 的指令會以對應的選項執行 Telegram 本身的程式，例如 `--proxy list --json`。該程序會將指令交給執行中的 Telegram，並以 JSON 輸出回應。回應與錯誤都使用固定的英文用語，因此不涉及任何翻譯文字。附加元件會在背景執行，一次只執行一個指令，而且只用於 Telegram 7.6 或更新版本，因為較舊的版本不認得這些選項。附加元件會讀取執行中 Telegram 的命令列，以指定相同的資料夾。含有密碼的代理伺服器連結與資料夾的變更都透過管道傳送，其他程式無法從命令列讀取。變更資料夾時會附上所依據的修訂版本，若資料夾在這之後已變更，Telegram 會拒絕。程式碼位於 `globalPlugins/_telegramCli.py`。

Telegram 為訊息的每個部分各提供一個儲存格，例如傳送者、被回覆的訊息、文字與時間。從 Telegram Desktop 7.5.4 開始，每個儲存格都有固定的識別碼，透過 UIA 的 AutomationId 公開，儲存格的名稱則是該部分的內容。附加元件只憑 `reply` 儲存格辨識回覆，因此任何介面語言都能找到回覆，訊息內容、傳送者名稱或轉傳來源中的冒號也不會被誤認為回覆。Telegram 將這個儲存格表述為「In reply to {name}: {text}」，沒有為名稱單獨提供儲存格，因此以第一個冒號作為名稱的結尾：若名稱本身含有冒號，名稱會在該處被截斷，其餘部分會當作原始訊息的一部分讀出。若翻譯沒有冒號，類似 Unigram 的方式會保留 Telegram 的讀法。類似 LINE MR 的方式會把原始訊息放在以 `delivery` 儲存格內容開頭的那一行之前。對於 `左方向鍵`，附加元件內建了 Telegram 各語言對這句話的翻譯，因此只讀出名稱與內容；若遇到未知的翻譯，則讀出整個儲存格。無論哪種情況，原始訊息都不會有任何遺漏。

訊息與聊天室清單的朗讀調整也使用這些識別碼，因此不需要從各部分的順序或用語猜測。只有「已讀」與其他狀態共用同一個儲存格，但不論狀態為何，Telegram 給這個儲存格的標籤都是「已讀」，因此內容與標籤相同就代表已讀。聊天室清單沒有這樣的標籤，附加元件會沿用從訊息學到的詞；在遇到已讀的訊息之前，則以 Telegram 各語言的翻譯辨識。導覽與播放器指令以 AutomationId 中的類別路徑尋找目標。選單項目沒有識別碼，因此 `Enter` 與 `Backspace` 會開啟訊息的快顯功能表，再以文字找出「回覆」或「編輯」。「回覆」會從 `reply` 儲存格的標籤學習，不足時才使用 Telegram 各語言的翻譯；「編輯」沒有出現在任何標籤中，只能依翻譯尋找。

Telegram 沒有提供螢幕閱讀器模式的屬性，但只要此模式啟用，每個主視窗頂端就會有一個橫幅。橫幅沒有無障礙名稱，因此 `NVDA+Alt+V` 直接在視窗內依類別尋找它，不涉及任何翻譯文字。隱藏的元件不會出現在 UIA 樹中，因此視窗可讀取但沒有橫幅，就表示此模式已停用。Telegram 的版本取自程式檔案。

所有指令都由全域外掛程式擁有，並以限定的擁有者解析本附加元件的 app module，避免其他附加元件搶走共用的 `appModules/telegram.py` 名額。指令只定義一次、且定義在一直執行的外掛程式中，NVDA 的「輸入手勢」對話方塊才會為每個指令保留單一且可重新指定的項目；每個指令會自行檢查前景視窗，並在 Telegram 不在前景時將按鍵傳給該程式。

## 社群與支援

* **Telegram 官方頻道**：[tdesktopnvda](https://t.me/tdesktopnvda)
* **Telegram 使用者群組**：[tdesktopnvda_group](https://t.me/tdesktopnvda_group)
* **原始碼與問題追蹤**：[keyang556/tdesktopnvda](https://github.com/keyang556/tdesktopnvda)
* **開發者聯絡方式**：[Ken Chang](https://t.me/Keyang556) <lindsay714322@gmail.com>

## 致謝

導覽、播放器、回覆與編輯指令，以及朗讀調整，改寫自 Kostya Gladkiy 的 [UnigramPlus](https://github.com/Kostya-Gladkiy/UnigramPlus)。中文以外的語言，以及俄文的部分翻譯，取自 UnigramPlus 的譯者。Telegram 本身的用詞取自其[官方語言檔](https://translations.telegram.org/)。尚未翻譯的文字會以英文顯示。

## 支援版本

* Telegram Desktop for Windows 7.6 或更新版本。
* NVDA 2024.1 或更新版本。

## 從原始碼建置

在此存放庫根目錄執行：

```powershell
uv run scons
```

產生的 `.nvda-addon` 套件可透過 NVDA 附加元件商店安裝。
