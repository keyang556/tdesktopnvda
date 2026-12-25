# Telegram 電腦版 NVDA 無障礙附加元件

* 作者：[Ken Chang](https://t.me/Keyang556)
* [Telegram 頻道](https://t.me/tdesktopnvda)
* [Telegram 使用者群組](https://t.me/tdesktopnvda_group)

## 概述

Telegram 電腦版 NVDA 無障礙附加元件適用於 Windows 版 Telegram Desktop。此附加元件提供直接導覽與通話指令，提供三種回覆訊息的朗讀方式，並保留 Telegram 原有的無障礙行為與控制項名稱。

## 功能

* `Alt+1` 將焦點移至聊天室清單中已選取的聊天室；沒有選取項目時，則移至第一個聊天室。
* `Alt+M` 開啟 Telegram 主選單。
* `Alt+2`、`Alt+4` 與 `Alt+D` 分別將焦點移至目前聊天室的訊息清單、側欄中已選取的聊天室資料夾，以及訊息輸入框。
* 在訊息上按 `Ctrl+Enter` 會開啟其中的連結；若有多個連結，則列出供選擇。只提供網頁、電子郵件和 Telegram 連結，訊息中的檔案路徑永遠不會被開啟。在其他位置（例如訊息輸入框），`Ctrl+Enter` 會原樣交給 Telegram。
* 回覆訊息有三種朗讀方式，可在 NVDA 設定中選擇：Telegram 預設，先讀出整則原始訊息再讀回覆；類似 Unigram，先讀出回覆的對象，接著只讀回覆內容；類似 LINE MR，先讀回覆內容，再讀「原始訊息：」加上原始訊息的內容。預設為類似 Unigram。除了「原始訊息」之外，都保留 Telegram 本身的用語，因此會跟隨 Telegram 的介面語言。
* 在回覆訊息上按 `左方向鍵` 會讀出原始訊息的傳送者名稱與完整內容，與 UnigramPlus 相同，例如「Bob: Meet at 10:30?」。此功能不受所選朗讀方式影響。
* 在訊息上按 `Enter` 會回覆該訊息，按 `Backspace` 會編輯該訊息。已選取訊息時，`Backspace` 仍會依 Telegram 原本的行為刪除選取的訊息。
* Telegram 位於前景時，你在目前聊天室傳送的訊息送出後會播放音效；大型檔案則在上傳完成後播放。在「我的收藏」中，Telegram 不會提供傳送狀態，因此訊息一出現就播放音效，且不朗讀該訊息。可在附加元件的設定中關閉。
* 在訊息上按 `Ctrl+S` 會儲存其中的檔案、照片、影片或錄音；一則訊息有多個檔案時會全部儲存。在檔案上按 `空白鍵` 會下載該檔案，已下載時則在資料夾中顯示。兩者都使用 Telegram 本身的選單，不會移動滑鼠。在其他訊息上、已選取其他訊息時，以及其他任何位置，這兩個按鍵都會原樣交給 Telegram：`空白鍵` 仍可播放或暫停語音訊息、音樂與圓形影片，訊息輸入框中的 `Ctrl+S` 也維持 Telegram 原本的功能。
* `Alt+S` 切換語音訊息的播放速度並讀出新的速度，`Alt+E` 關閉音訊播放器，焦點都會留在原處。
* 加入 UnigramPlus 對訊息與聊天室清單的朗讀調整，每一項都有各自的設定。省略聊天室清單內容的項目預設為關閉。
* `Alt+Y`、`Alt+N`、`Alt+A` 與 `Alt+V` 分別用來接聽通話、拒接或掛斷、開關麥克風，以及開關攝影機。每個指令都會以 Telegram 本身的用語報出所執行的動作，因此會跟隨 Telegram 的介面語言。
* `NVDA+Alt+V` 會開啟唯讀視窗，顯示 Telegram Desktop 與本附加元件的版本，以及 Telegram 的螢幕閱讀器模式是否啟用，與 UnigramPlus 相同。按 `Escape` 可關閉視窗。
* 所有指令都會列在 NVDA 的「輸入手勢」對話方塊中，歸類於「Telegram Desktop Accessibility」，因此可以自行變更或移除預設快速鍵。在 Telegram 以外的程式，按鍵會原封不動地傳給該程式。
* 主選單的結構性控制項（例如個人資料與帳號）、未命名的輸入列控制項，以及頂端列的建議項目，都會取得可用的無障礙標籤。Telegram 已提供的真實名稱一律保留。
* 當 UnigramPlus 或其他附加元件搶到 Telegram 共用的 app module 名額時，會由前景偵測的備援機制繼續提供這些快速鍵與標籤，且不會在 Telegram 以外綁定按鍵。
* 聊天室與通話控制項的識別使用 Telegram 穩定的 UIA 類別資訊，不使用翻譯後的控制項名稱，因此不受 Telegram 介面語言影響。
* 只公開 Telegram 內部 C++ 類別路徑的控制項不再朗讀該路徑；Telegram 提供的其他名稱不會被取代。

## 使用方式

安裝附加元件並依提示重新啟動 NVDA 後，即可在 Telegram 主視窗使用這些快速鍵，不需要另外設定。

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
| **訊息傳送後播放音效** | 開啟 | 自己在目前聊天室的訊息送出後播放音效。 |
| **進入聊天室清單和訊息清單時省略清單名稱** | 關閉 | 焦點進入這兩個清單時，直接讀出所在的聊天室或訊息。 |

如果 `Alt+1` 找不到聊天室清單或清單是空的，NVDA 會說明原因。如果目前的 Telegram 畫面沒有主選單，按下 `Alt+M` 時 NVDA 會提示主選單無法使用。找不到對應的控制項時，通話指令會提示沒有來電或目前未在通話中。通話會在獨立視窗中進行，因此即使 Telegram 主視窗在前景，通話指令仍然可用。

其他導覽與播放器指令在找不到目標或沒有播放內容時也會提示；訊息無法回覆或編輯時，`Enter` 與 `Backspace` 會說明。`Alt+4` 需要在側欄顯示聊天室資料夾。

`NVDA+Alt+V` 顯示的是 Telegram 本身的螢幕閱讀器模式。Telegram 偵測到螢幕閱讀器時會啟用此模式，並在啟用期間於視窗頂端顯示橫幅。如果 NVDA 執行中卻顯示「已停用」，很可能是先前在 Telegram 中停用了此模式：請開啟 Telegram 的「設定」>「進階」，在螢幕閱讀器區段關閉「停用螢幕閱讀器模式」（英文介面為「Disable screen reader mode」）。只有在此模式被停用時，Telegram 才會顯示該選項。「無法判斷」表示無法讀取 Telegram 主視窗，例如主視窗已縮小到系統匣。

若要改用其他按鍵，請開啟「NVDA 功能表」>「偏好設定」>「輸入手勢」，展開「Telegram Desktop Accessibility」分類，再為任一指令新增或移除手勢。

## 將 Telegram 切換為繁體中文

1. 開啟 Telegram，按下 **Main menu** 按鈕。
2. 按 `Tab` 找到 **Settings**，再按 `Enter`。
3. 按 `Tab` 找到 **Language**，再按 `Enter`。
4. 選擇 **繁體中文**。
5. 找到 **OK** 並按下，完成語言切換。

## 快速鍵

> 「提供者」欄中，`附加元件` 表示由本附加元件提供的快速鍵，`Telegram Desktop` 表示 Telegram Desktop 內建的快速鍵。
>
> **提示：**附加元件的快速鍵可從「NVDA 功能表」>「偏好設定」>「輸入手勢」自行變更。

### 聊天室

| 快速鍵 | 提供者 | 功能 |
|---|---|---|
| **Alt+1** | 附加元件 | 將焦點移至聊天室清單 |
| **Alt+2** | 附加元件 | 將焦點移至訊息清單 |
| **Alt+D** | 附加元件 | 將焦點移至訊息輸入框 |
| **Ctrl+Enter** | 附加元件 | 開啟所選訊息中的連結，或從其中的多個連結中選擇一個 |
| **左方向鍵** | 附加元件 | 讀出所選回覆訊息所回覆的原始訊息的傳送者與內容 |
| **上 / 下 / Page Up / Page Down** | Telegram Desktop | 在聊天室內導覽 |
| **Shift+捲動** | Telegram Desktop | 加速聊天室內導覽 |
| **上 / 左 / 右 / 下** | Telegram Desktop | 導覽建議的貼圖 |
| **左 / 右** | Telegram Desktop | 導覽建議的表情符號 |
| **Ctrl+Tab / Ctrl+Page Down / Alt+下** | Telegram Desktop | 移至下一個聊天室 |
| **Ctrl+Shift+Tab / Ctrl+Page Up / Alt+上** | Telegram Desktop | 移至上一個聊天室 |
| **Esc** | Telegram Desktop | 離開、返回或取消目前動作 |
| **Ctrl+O** | Telegram Desktop | 傳送檔案 |

### 通話

| 快速鍵 | 提供者 | 功能 |
|---|---|---|
| **Alt+Y** | 附加元件 | 接聽來電 |
| **Alt+N** | 附加元件 | 拒接來電，或掛斷進行中的通話 |
| **Alt+A** | 附加元件 | 通話中開啟或關閉麥克風 |
| **Alt+V** | 附加元件 | 通話中開啟或關閉攝影機 |

### 語音訊息與音樂

| 快速鍵 | 提供者 | 功能 |
|---|---|---|
| **Alt+S** | 附加元件 | 切換語音訊息的播放速度 |
| **Alt+E** | 附加元件 | 關閉音訊播放器 |

### 資料夾

| 快速鍵 | 提供者 | 功能 |
|---|---|---|
| **Alt+4** | 附加元件 | 將焦點移至側欄中已選取的聊天室資料夾 |
| **Ctrl+Shift+下** | Telegram Desktop | 移至下一個資料夾 |
| **Ctrl+Shift+上** | Telegram Desktop | 移至上一個資料夾 |
| **Ctrl+1 至 Ctrl+7** | Telegram Desktop | 直接跳至指定資料夾 |
| **Ctrl+8** | Telegram Desktop | 跳至最後一個資料夾 |

### 訊息

| 快速鍵 | 提供者 | 功能 |
|---|---|---|
| **Enter** | 附加元件 | 回覆所選訊息 |
| **Backspace** | 附加元件 | 編輯所選訊息 |
| **Ctrl+S** | 附加元件 | 儲存所選訊息中的檔案或照片；該訊息已被選取時，儲存所有選取的訊息 |
| **空白鍵** | 附加元件 | 下載所選訊息中的檔案，或在資料夾中顯示 |
| **空白鍵** | Telegram Desktop | 播放或暫停所選的語音訊息、音樂或圓形影片 |
| **Ctrl+空白鍵** | Telegram Desktop | 選取焦點所在的訊息 |
| **Ctrl+上 / Ctrl+下** | Telegram Desktop | 回覆訊息 |
| **Ctrl+下 / Esc** | Telegram Desktop | 取消回覆 |
| **上** | Telegram Desktop | 編輯最後傳送的訊息 |
| **Delete** | Telegram Desktop | 刪除目前選取的訊息 |
| **Ctrl+數字鍵台加號 / Ctrl+數字鍵台減號** | Telegram Desktop | 放大或縮小圖片／影片 |
| **Ctrl+按一下名稱** | Telegram Desktop | 從行內訊息開啟機器人個人檔案 |

### 搜尋

| 快速鍵 | 提供者 | 功能 |
|---|---|---|
| **Ctrl+F** | Telegram Desktop | 搜尋目前聊天室 |
| **Esc** | Telegram Desktop | 離開搜尋 |
| **Ctrl+J** | Telegram Desktop | 搜尋聯絡人 |

### 快速分享面板

| 快速鍵 | 提供者 | 功能 |
|---|---|---|
| **上 / 下** | Telegram Desktop | 在面板中導覽 |
| **Enter** | Telegram Desktop | 選擇聊天室 |
| **Backspace / Delete** | Telegram Desktop | 移除聊天室 |
| **Ctrl+Enter** | Telegram Desktop | 傳送訊息 |

### 跳至

| 快速鍵 | 提供者 | 功能 |
|---|---|---|
| **Alt+Enter** | Telegram Desktop | 跳至聊天室底部，或將聊天室清單捲至頂端 |
| **Ctrl+0** | Telegram Desktop | 開啟「我的收藏」 |
| **Ctrl+1 至 Ctrl+5** | Telegram Desktop | 沒有資料夾時，直接跳至指定的置頂聊天室 |
| **Ctrl+9** | Telegram Desktop | 開啟「封存的聊天室」 |

### 視窗

| 快速鍵 | 提供者 | 功能 |
|---|---|---|
| **Alt+M** | 附加元件 | 開啟主選單 |
| **NVDA+Alt+V** | 附加元件 | 在唯讀視窗中開啟 Telegram Desktop 與附加元件的版本，以及 Telegram 螢幕閱讀器模式的狀態 |
| **Ctrl+W / Alt+F4** | Telegram Desktop | 最小化至系統匣 |
| **Ctrl+Q** | Telegram Desktop | 結束 Telegram |
| **Ctrl+L** | Telegram Desktop | 鎖定 Telegram |
| **Ctrl+M** | Telegram Desktop | 最小化 Telegram |

### 選取的文字

| 快速鍵 | 提供者 | 功能 |
|---|---|---|
| **Ctrl+B** | Telegram Desktop | 粗體 |
| **Ctrl+I** | Telegram Desktop | 斜體 |
| **Ctrl+K** | Telegram Desktop | 建立連結 |
| **Ctrl+U** | Telegram Desktop | 底線 |
| **Ctrl+Shift+M** | Telegram Desktop | 等寬文字 |
| **Ctrl+Shift+N** | Telegram Desktop | 清除格式／純文字 |
| **Ctrl+Shift+P** | Telegram Desktop | 防雷格式 |
| **Ctrl+Shift+X** | Telegram Desktop | 刪除線 |
| **Ctrl+Shift+句點** | Telegram Desktop | 引言 |

### 滑鼠快捷操作

| 快速鍵 | 提供者 | 功能 |
|---|---|---|
| **按兩下訊息** | Telegram Desktop | 回覆 |
| **從訊息向外拖曳** | Telegram Desktop | 選取多則訊息 |
| **將滑鼠停在時間戳記上** | Telegram Desktop | 顯示訊息資訊 |
| **將滑鼠停在投票百分比上** | Telegram Desktop | 顯示票數 |
| **將訊息拖曳至清單中的聊天室** | Telegram Desktop | 將訊息轉傳至該聊天室 |
| **返回** | Telegram Desktop | 離開「封存的聊天室」 |
| **上傳圖片後按一下預覽** | Telegram Desktop | 編輯媒體 |
| **在「傳送」按鈕按一下滑鼠右鍵** | Telegram Desktop | 無聲傳送或排程訊息 |

## 已知限制

* 一則訊息有多個檔案或照片時，`Ctrl+S` 會全部儲存，目前還無法只下載其中一個，例如五個檔案中的第三個。只需要第一個檔案時，請在訊息上按 `應用程式鍵` 或 `Shift+F10` 開啟選單，再選擇「另存新檔」；此方式適用於新版聊天介面（Telegram Desktop 從 7.3.4 開始預設使用），但不適用於照片。`空白鍵` 會在資料夾中顯示第一個檔案；第一個檔案尚未下載時，則會全部下載。
* 附加元件無法在 Telegram 內開啟照片、影片或文件，因為 Telegram 沒有提供以鍵盤開啟的方式。請先儲存或在資料夾中顯示，再從該處開啟。
* 在 Telegram 的傳統聊天介面中，`空白鍵` 不會處理檔案，因為該介面的選單無法得知檔案是否已下載。`Ctrl+S` 在兩種介面中都能使用。

## 實作方式

Telegram Desktop 修補過的 Qt 無障礙提供者會透過 UIA 公開 RTTI 類別名稱。附加元件以 `Dialogs::InnerWidget` 識別聊天室清單，因此不需要比對在地化後的無障礙名稱。主選單指令則以 UIA 座標命中測試在左上角尋找 Telegram 原生的按鈕，同時支援 `Dialogs::Widget` 與資料夾側欄兩種版面，必要時再回到既有的提供者端子樹查詢。

Telegram 的通話面板把每個控制項都建立成 `Ui::CallButton`，由左至右排列為分享畫面、攝影機、取消或拒接、接聽或掛斷、麥克風、加入成員。其中只有攝影機與麥克風帶有裝置選擇的角落按鈕，因此附加元件以該角落按鈕辨識這兩者，其餘則依它們在這一排中的位置辨識。尋找控制項時完全不讀取翻譯後的名稱；只有在報出動作時才讀取名稱，因為每個按鈕的名稱就是按下後會執行的動作。

Telegram 為訊息的每個部分各提供一個儲存格，例如傳送者、被回覆的訊息、文字與時間。從 Telegram Desktop 7.5.4 開始，每個儲存格都有固定的識別碼，透過 UIA 的 AutomationId 公開，儲存格的名稱則是該部分的內容。附加元件只憑 `reply` 儲存格辨識回覆，因此任何介面語言都能找到回覆，訊息內容、傳送者名稱或轉寄來源中的冒號也不會被誤認為回覆。Telegram 將這個儲存格表述為「In reply to {name}: {text}」，沒有為名稱單獨提供儲存格，因此以第一個冒號作為名稱的結尾：若名稱本身含有冒號，名稱會在該處被截斷，其餘部分會當作原始訊息的一部分讀出。若翻譯沒有冒號，類似 Unigram 的方式會保留 Telegram 的讀法。類似 LINE MR 的方式會把原始訊息放在以 `delivery` 儲存格內容開頭的那一行之前。對於 `左方向鍵`，附加元件內建了 Telegram 各語言對這句話的翻譯，因此只讀出名稱與內容；若遇到未知的翻譯，則讀出整個儲存格。無論哪種情況，原始訊息都不會有任何遺漏。

訊息與聊天室清單的朗讀調整也使用這些識別碼，因此不需要從各部分的順序或用語猜測。只有「已讀」與其他狀態共用同一個儲存格，但不論狀態為何，Telegram 給這個儲存格的標籤都是「已讀」，因此內容與標籤相同就代表已讀。聊天室清單沒有這樣的標籤，附加元件會沿用從訊息學到的詞；在遇到已讀的訊息之前，則以 Telegram 各語言的翻譯辨識。導覽與播放器指令以 AutomationId 中的類別路徑尋找目標。選單項目沒有識別碼，因此 `Enter` 與 `Backspace` 會開啟訊息的快顯功能表，再以文字找出「回覆」或「編輯」。「回覆」會從 `reply` 儲存格的標籤學習，不足時才使用 Telegram 各語言的翻譯；「編輯」沒有出現在任何標籤中，只能依翻譯尋找。

Telegram 沒有提供螢幕閱讀器模式的屬性，但只要此模式啟用，每個主視窗頂端就會有一個橫幅。橫幅沒有無障礙名稱，因此 `NVDA+Alt+V` 直接在視窗內依類別尋找它，不涉及任何翻譯文字。隱藏的元件不會出現在 UIA 樹中，因此視窗可讀取但沒有橫幅，就表示此模式已停用。Telegram 的版本取自程式檔案。

所有指令都由全域外掛程式擁有，並以限定的擁有者解析本附加元件的 app module，避免其他附加元件搶走共用的 `appModules/telegram.py` 名額。指令只定義一次、且定義在一直執行的外掛程式中，NVDA 的「輸入手勢」對話方塊才會為每個指令保留單一且可重新指定的項目；每個指令會自行檢查前景視窗，並在 Telegram 不在前景時將按鍵傳給該程式。

## 社群與支援

* **Telegram 官方頻道**：[tdesktopnvda](https://t.me/tdesktopnvda)
* **Telegram 使用者群組**：[tdesktopnvda_group](https://t.me/tdesktopnvda_group)
* **原始碼與問題追蹤**：[keyang556/tdesktopnvda](https://github.com/keyang556/tdesktopnvda)
* **開發者聯絡方式**：[Ken Chang](https://t.me/Keyang556) <lindsay714322@gmail.com>

## 致謝

導覽、播放器、回覆與編輯指令，以及朗讀調整，改寫自 Kostya Gladkiy 的 [UnigramPlus](https://github.com/Kostya-Gladkiy/UnigramPlus)。中文以外的語言，以及俄文的部分翻譯，取自 UnigramPlus 的譯者；尚未翻譯的文字會以英文顯示。

## 支援版本

* Telegram Desktop for Windows 7.5.4 或更新版本。
* NVDA 2024.1 或更新版本。

## 從原始碼建置

在此存放庫根目錄執行：

```powershell
uv run scons
```

產生的 `.nvda-addon` 套件可透過 NVDA 附加元件商店安裝。
