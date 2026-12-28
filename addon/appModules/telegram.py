# A part of Telegram Desktop Accessibility for NVDA
# Copyright (C) 2026 Ken Chang
# This file is covered by the GNU General Public License.
# See the file COPYING.txt for more details.

"""App module for Telegram Desktop."""

from __future__ import annotations

import os
import re
import time
from collections.abc import Callable, Iterable, Iterator
from difflib import SequenceMatcher
from typing import Any, NamedTuple, cast

import addonHandler
import api
import appModuleHandler
import config
import controlTypes
import core
from keyboardHandler import KeyboardInputGesture
from logHandler import log
import ui
import winUser

try:
	from comInterfaces.UIAutomationClient import IUIAutomationInvokePattern, tagPOINT
	from NVDAObjects.UIA import UIA
	import UIAHandler
except ImportError:
	# Linda, the port of NVDA to Linux, has no UI Automation. The functions that
	# need it are replaced at the end of this module.
	_hasUIA = False
	# This module takes the place of Linda's own for Telegram, so it extends that one.
	from nvdaBuiltin.appModules.telegram import AppModule as _BaseAppModule
else:
	_hasUIA = True
	_BaseAppModule = appModuleHandler.AppModule


# Qualified loading from the companion global plug-in can execute this module
# outside NVDA's ordinary app-module importer. UnigramPlus also loads this file
# from a temporary module that is not registered in sys.modules, where NVDA's
# frame-based initTranslation cannot install attributes on the caller module.
# Resolve the owning add-on directly so both loading paths remain valid.
if "_" not in globals():
	_ = addonHandler.getCodeAddon().getTranslationsInstance().gettext


_CALL_BUTTON_CLASS_NAME = "Ui::CallButton"
_CHAT_LIST_CLASS_NAME = "Dialogs::InnerWidget"
_DIALOGS_WIDGET_CLASS_NAME = "Dialogs::Widget"
_ICON_BUTTON_CLASS_NAME = "Ui::IconButton"
_MAIN_WINDOW_CLASS_NAME = "MainWindow"
_SIDEBAR_BUTTON_CLASS_NAME = "Ui::SideBarButton"
# The bar Telegram shows along the top of a main window for as long as its
# screen reader mode is active, and the widget that directly holds it.
_MAIN_WINDOW_BODY_CLASS_NAME = "Ui::RpWidget"
_WINDOW_BAR_CLASS_NAME = "Ui::SlideWrap<class Ui::`anonymous namespace'::Bar>"
_RTTI_CLASS_PREFIXES = ("class ", "struct ")
_MAIN_MENU_CLASS_NAMES = {
	"Window::MainMenu": _("Main menu"),
	"Ui::UserpicButton": _("Profile"),
	"Window::MainMenu::ToggleAccountsButton": _("Accounts"),
}
_COMPOSER_AUTOMATION_ID_NAMES = {
	"ButtonStickers": _("Emoji, stickers, and GIFs"),
	"btnVoiceMessage": _("Record voice message"),
}
_TOP_BAR_SUGGESTION_CLASS_NAME = "Dialogs::TopBarSuggestionContent"
_MAIN_MENU_POINT_X_OFFSETS = (32, 56, 80)
# The standard toggle occupies y=7..47 in Telegram's 40 px style, while the
# folder-sidebar button extends farther down. Sample both regions.
_MAIN_MENU_POINT_Y_OFFSETS = (24, 40, 52, 76, 100)
# Telegram keeps folder buttons inside a scrolled container, while the menu
# button above them is outside it.
_SCROLLED_CONTAINER_CLASS_NAMES = ("Ui::ScrollArea", "Ui::ElasticScroll", "Ui::VerticalLayout")
_MAX_UIA_PARENT_STEPS = 16
_MAX_SIBLING_STEPS = 32
# The suggestion strip keeps its wording in child labels. Keep this walk small
# so a focus event can never expand a meaningful part of Telegram's UIA tree.
_MAX_SUGGESTION_TEXT_NODES = 24
_MAX_SUGGESTION_TEXT_DEPTH = 4

# Ctrl+Enter on a message lists the links in it. A message row is a list item
# in one of Telegram's message lists: HistoryInner in the classic chat view, or
# HistoryView::ListWidget in the chat view that Telegram 7.3.4 made the default
# (and in its replies, scheduled and pinned sections). NVDA gives a UIA object
# its AutomationId but no class name, so the list is recognised by its class in
# Telegram's RTTI-based AutomationId chain, which no display language changes.
_CLASSIC_MESSAGE_LIST_CLASS_NAME = "HistoryInner"
_NEW_MESSAGE_LIST_CLASS_NAME = "HistoryView::ListWidget"
_MESSAGE_LIST_CLASS_NAMES = (_NEW_MESSAGE_LIST_CLASS_NAME, _CLASSIC_MESSAGE_LIST_CLASS_NAME)
# One pass over the message text, so a span can only ever be one kind of link.
# Only web, mail and Telegram links are recognised: a message is written by
# someone else, so a file path or other scheme in it is never opened.
_MESSAGE_LINK_PATTERN = re.compile(
	r"(?P<uri>(?:(?:https?|tg)://|mailto:)[^\s<>\u200e\u200f]+)"
	r"|(?P<www>www\.[^\s<>\u200e\u200f]+)"
	r"|(?P<email>(?<![\w.+-])[\w.+-]+@[\w-]+(?:\.[\w-]+)+)"
	r"|(?P<domain>(?<![\w@.\\/-])(?:[\w-]+\.)+(?P<tld>[A-Za-z0-9]{2,24})"
	r"(?P<domainRest>[/?#][^\s<>\u200e\u200f]*)?)",
	re.IGNORECASE,
)
_OPENABLE_SCHEMES = ("http:", "https:", "mailto:", "tg:")

#: This add-on's section of NVDA's configuration, registered by the global plug-in.
CONFIG_SECTION = "telegramDesktop"
REPLY_READING = "replyReading"
#: Telegram's own reading: who is answered and the original message, then the reply.
REPLY_READING_TELEGRAM = "telegram"
#: Like Unigram: who is answered, then the reply, without the original message.
REPLY_READING_UNIGRAM = "unigram"
#: Like LINE MR: who is answered, then the reply, then the original message.
REPLY_READING_LINE_MR = "lineMR"
#: Whose names a message says. In a group, other people's names are always said.
SENDER_NAMES = "senderNames"
SENDER_NAMES_ALL = "all"
SENDER_NAMES_SENT = "sent"
SENDER_NAMES_RECEIVED = "received"
SENDER_NAMES_NONE = "none"
#: Say "You" in place of Telegram's "Me" as the sender of one's own messages.
SAY_YOU = "sayYou"
#: Leave "Seen" out of one's own messages. "Not seen" is always said.
OMIT_SEEN = "omitSeen"
#: Read the text of a message before the line that describes its media.
TEXT_BEFORE_MEDIA = "textBeforeMedia"
#: Leave "Received" and "Seen" out of the chat list.
OMIT_CHAT_STATUS = "omitChatStatus"
#: Where the chat list says the type of a chat, such as "Group".
CHAT_TYPE_POSITION = "chatTypePosition"
CHAT_TYPE_BEFORE_NAME = "beforeName"
CHAT_TYPE_AFTER_NAME = "afterName"
CHAT_TYPE_NOT_SAID = "none"
#: Say that a chat in the chat list is muted.
SAY_MUTED_CHATS = "sayMutedChats"
#: Leave out the name of the chat list and of the message list when focus enters them.
OMIT_LIST_NAMES = "omitListNames"
# Whether messages that arrive in the open chat are read at once.
READ_NEW_MESSAGES = "readNewMessages"
# Whether a sound tells that a message in the open chat has been sent.
PLAY_SENT_SOUND = "playSentSound"
CONFIG_SPEC = {
	# How a reply is read on focus. Left Arrow reads the original message in any case.
	REPLY_READING: (
		f'option("{REPLY_READING_TELEGRAM}", "{REPLY_READING_UNIGRAM}", "{REPLY_READING_LINE_MR}",'
		f' default="{REPLY_READING_UNIGRAM}")'
	),
	SENDER_NAMES: (
		f'option("{SENDER_NAMES_ALL}", "{SENDER_NAMES_SENT}", "{SENDER_NAMES_RECEIVED}",'
		f' "{SENDER_NAMES_NONE}", default="{SENDER_NAMES_ALL}")'
	),
	SAY_YOU: "boolean(default=True)",
	OMIT_SEEN: "boolean(default=True)",
	TEXT_BEFORE_MEDIA: "boolean(default=False)",
	OMIT_CHAT_STATUS: "boolean(default=False)",
	CHAT_TYPE_POSITION: (
		f'option("{CHAT_TYPE_BEFORE_NAME}", "{CHAT_TYPE_AFTER_NAME}", "{CHAT_TYPE_NOT_SAID}",'
		f' default="{CHAT_TYPE_BEFORE_NAME}")'
	),
	SAY_MUTED_CHATS: "boolean(default=True)",
	OMIT_LIST_NAMES: "boolean(default=False)",
	READ_NEW_MESSAGES: "boolean(default=True)",
	PLAY_SENT_SOUND: "boolean(default=True)",
}
# The defaults again, for when the global plug-in has not registered the settings.
_SETTING_DEFAULTS: dict[str, Any] = {
	REPLY_READING: REPLY_READING_UNIGRAM,
	SENDER_NAMES: SENDER_NAMES_ALL,
	SAY_YOU: True,
	OMIT_SEEN: True,
	TEXT_BEFORE_MEDIA: False,
	OMIT_CHAT_STATUS: False,
	CHAT_TYPE_POSITION: CHAT_TYPE_BEFORE_NAME,
	SAY_MUTED_CHATS: True,
	OMIT_LIST_NAMES: False,
	READ_NEW_MESSAGES: True,
	PLAY_SENT_SOUND: True,
}
# Telegram gives each part of a message a cell of its own, and since 7.5.4 each
# cell carries a fixed, untranslated AutomationId naming the part it holds.
_REPLY_CELL_AUTOMATION_ID = "reply"
_DELIVERY_CELL_AUTOMATION_ID = "delivery"
_EDITED_CELL_AUTOMATION_ID = "edited"
_TIME_CELL_AUTOMATION_ID = "time"
_SEEN_CELL_AUTOMATION_ID = "seen"
_SENDER_CELL_AUTOMATION_ID = "sender"
_TEXT_CELL_AUTOMATION_ID = "message"
_TYPE_CELL_AUTOMATION_ID = "type"
_NAME_CELL_AUTOMATION_ID = "name"
_MUTED_CELL_AUTOMATION_ID = "muted"
# The cells Telegram joins with commas into the line that describes a file or a
# photo, in its order. A file's line leaves out the spoiler, a photo's has it.
_MEDIA_CELL_AUTOMATION_IDS = (
	"media_type",
	"spoiler",
	"sticker_emoji",
	"download",
	"played",
	"artist",
	"title",
	"filename",
	"duration",
	"dimensions",
	"file_size",
)
# Only a document has the first of these cells: a file, a video, music, a recording
# and so on. Of the rest, only a photo has the second one.
_DOWNLOAD_CELL_AUTOMATION_ID = "download"
_DIMENSIONS_CELL_AUTOMATION_ID = "dimensions"
_FILE_NAME_CELL_AUTOMATION_ID = "filename"
# The names for which Telegram can take a file for audio, which Space plays: those of
# NameType::Audio and NameType::Video in core/mime_type.cpp.
_AUDIO_FILE_EXTENSIONS = frozenset(
	"aac ac3 aif amr caf cda cue flac m4a m4b mid midi mp3 ogg opus wav wma".split(),
)
_VIDEO_FILE_EXTENSIONS = frozenset(
	"3g2 3gp 3gpp aep avi flv h264 m4s m4v mkv mov mp4 mpeg mpg ogv srt tgs tgv vob webm wmv".split(),
)
# The cells of a message, besides its text, that stay the same while it is downloaded,
# played, read, or gets reactions and views.
_LASTING_CELL_AUTOMATION_IDS = (
	_SENDER_CELL_AUTOMATION_ID,
	_TIME_CELL_AUTOMATION_ID,
	"title",
	_FILE_NAME_CELL_AUTOMATION_ID,
	"duration",
	"poll_question",
)
# The cells of a chat that come before its last message, in the order in which
# Telegram joins them with commas into the name of the chat's row.
_CHAT_CELL_AUTOMATION_IDS = (
	_TYPE_CELL_AUTOMATION_ID,
	_NAME_CELL_AUTOMATION_ID,
	"warning",
	"premium",
	"verified",
	"activity",
	_MUTED_CELL_AUTOMATION_ID,
	"pinned",
	"draft",
	"unread",
	"mention",
)
# One cell holds "Seen", "Not seen", "Sending" or "Failed", with nothing but the
# words to tell them apart, and a menu command has only its words too. These are
# Telegram's translations of lng_sr_message_seen, lng_context_reply_msg and
# lng_context_edit_msg, from the same export as the reply wordings below.
# ``_learnTelegramWords`` adds the first two in any other language.
_SEEN_TEXTS = frozenset(
	(
		"Dibaca",
		"Dilihat",
		"Gesehen",
		"Gezien",
		"Görüldü",
		"Izlasīta",
		"Katsottu",
		"Koʻrildi",
		"Llegit",
		"Läst",
		"Nähtud",
		"Olvasott",
		"Oxunub",
		"Perskaityta",
		"Prebrano",
		"Prečítané",
		"Seen",
		"Set",
		"Sett",
		"Viděno",
		"Visto",
		"Viđeno",
		"Vu",
		"Văzut",
		"Wyświetlono",
		"Đã xem",
		"Αναγνώστηκε",
		"Виђено",
		"Көрілді",
		"Прагледжана",
		"Просмотрено",
		"Прочетено",
		"Прочитано",
		"Կարդացված",
		"נצפה",
		"تمت مشاهدتها",
		"دیده شده",
		"देखा गया",
		"पढिएको",
		"อ่านแล้ว",
		"წაკითხულია",
		"已讀",
		"已读",
		"見ました",
		"읽음",
	),
)
# Telegram's translations of lng_sr_message_not_seen, which opens a message just sent.
_NOT_SEEN_TEXTS = frozenset(
	(
		"Belum dibaca",
		"Chưa xem",
		"Ei katsottu",
		"Görülmedi",
		"Ikke set",
		"Ikke sett",
		"Koʻrilmagan",
		"Nav izlasīta",
		"Neperskaityta",
		"Neprečítané",
		"Neviděno",
		"Ni prebrano",
		"Nicht gesehen",
		"Nie wyświetlona",
		"Niet gezien",
		"Nije pročitano",
		"Nije viđeno",
		"No visto",
		"Non vista",
		"Non visto",
		"Non vu",
		"Not seen",
		"Nu a fost văzut",
		"Não vista",
		"Não visto",
		"Olvasatlan",
		"Oläst",
		"Oxunmayıb",
		"Per llegir",
		"Pole nähtud",
		"Tak dilihat",
		"Δεν αναγνώστηκε",
		"Көрілмеді",
		"Не прагледжана",
		"Не просмотрено",
		"Не прочитано",
		"Непрочетено",
		"Није виђено",
		"Չկարդացված",
		"לא נצפה",
		"دیده نشده",
		"नपढिएको",
		"नहीं देखा गया",
		"ยังไม่ได้อ่าน",
		"წაკითხული არ არის",
		"未讀",
		"未读",
		"閲覧なし",
		"확인하지 않음",
	),
)
_REPLY_COMMANDS = frozenset(
	(
		"Antwoorden",
		"Antworten",
		"Atbildēt",
		"Atsakyti",
		"Balas",
		"Cavab ver",
		"Javob yozish",
		"Odgovori",
		"Odpovedať",
		"Odpovědět",
		"Odpowiedz",
		"Reply",
		"Respon",
		"Responder",
		"Rispondi",
		"Répondre",
		"Răspunde",
		"Svar",
		"Svara",
		"Trả lời",
		"Vasta",
		"Vastaa",
		"Válasz",
		"Yanıtla",
		"Απάντηση",
		"Адказаць",
		"Відповісти",
		"Жауап",
		"Одговори",
		"Ответить",
		"Отговори",
		"Պատասխանել",
		"השב",
		"رد",
		"پاسخ",
		"जवाफ दिनुहोस्",
		"जवाब दें",
		"ตอบกลับ",
		"პასუხი",
		"回复",
		"回覆",
		"返信",
		"답장",
	),
)
_EDIT_COMMANDS = frozenset(
	(
		"Bearbeiten",
		"Düzenle",
		"Edit",
		"Edita",
		"Editar",
		"Editează",
		"Edytuj",
		"Modifica",
		"Modifier",
		"Muokkaa",
		"Muuda",
		"Redaguoti",
		"Redaktə et",
		"Rediger",
		"Redigera",
		"Rediģēt",
		"Sunting",
		"Szerkesztés",
		"Sửa",
		"Tahrirlash",
		"Ubah",
		"Upravit",
		"Upraviť",
		"Uredi",
		"Wijzig",
		"Επεξεργασία",
		"Змінити",
		"Изменить",
		"Редактирай",
		"Рэдагаваць",
		"Уреди",
		"Өңдеу",
		"Խմբագրել",
		"ערוך",
		"تحرير",
		"ویرایش",
		"संपादित करें",
		"सम्पादन गर्नुहोस्",
		"แก้ไข",
		"რედაქტირება",
		"編輯",
		"編集",
		"编辑",
		"수정",
	),
)
# The commands for the file of a message in its menu: lng_context_show_in_folder and
# lng_context_cancel_download, from the same export.
_SHOW_IN_FOLDER_COMMANDS = frozenset(
	(
		"Afficher le dossier",
		"Amosar no cartafol",
		"Arată în dosar",
		"Hiện thư mục",
		"Im Ordner anzeigen",
		"Joylashgan jildini ochish",
		"Klasörde Göster",
		"Megjelenítés mappában",
		"Mostra nella cartella",
		"Mostra-ho a la carpeta",
		"Mostrar en la carpeta",
		"Mostrar na Pasta",
		"Näita kaustas",
		"Näytä kansiossa",
		"Pokaż w folderze",
		"Prikaži u folderu",
		"Prikaži u mapi",
		"Prikaži v mapi",
		"Qovluqda göstər",
		"Rodyti aplanke",
		"Rādīt mapē",
		"Show in Folder",
		"Tampilkan dalam Folder",
		"Tunjuk dalam Folder",
		"Vis i mappe",
		"Visa i mapp",
		"Weergeven in map",
		"Zobrazit ve složce",
		"Zobraziť v priečinku",
		"Εμφάνιση στον φάκελο",
		"Бумадан көру",
		"Открыть папку с файлом",
		"Паказаць у папцы",
		"Покажи в папката",
		"Показати в теці",
		"Прикажи у фасцикли",
		"Ցուցադրել թղթապանակում",
		"הצג בתקייה",
		"نمایش در پوشه",
		"फ़ोल्डर में दिखाएँ",
		"फोल्डरमा देखाउनुहोस्",
		"แสดงในโฟลเดอร์",
		"საქაღალდეში ჩვენება",
		"フォルダを開く",
		"在資料夾中顯示",
		"打开文件夹",
		"폴더에서 보기",
	),
)
_CANCEL_DOWNLOAD_COMMANDS = frozenset(
	(
		"Annuler le téléchargement",
		"Annulla il download",
		"Annuller download",
		"Anulează descărcarea",
		"Anuluj pobieranie",
		"Atcelt lejupielādi",
		"Atšaukti atsisiuntimą",
		"Avbryt hämtning",
		"Avbryt nedlasting",
		"Batal Muat Turun",
		"Batalkan Unduhan",
		"Cancel Download",
		"Cancelar Download",
		"Cancelar a descarga",
		"Cancelar descarga",
		"Cancel·la la baixada",
		"Download abbrechen",
		"Download annuleren",
		"Endirməni ləğv et",
		"Hủy tải về",
		"Keskeytä lataus",
		"Letöltés megszakítása",
		"Otkaži preuzimanje",
		"Prekini preuzimanje",
		"Prekliči prenos",
		"Tühista allalaadimine",
		"Yuklab olishni bekor qilish",
		"Zrušit stahování",
		"Zrušiť sťahovanie",
		"İndirmeyi İptal Et",
		"Ακύρωση λήψης",
		"Жүктеуді тоқтату",
		"Откажи преузимање",
		"Отмени изтеглянето",
		"Отменить загрузку",
		"Скасаваць спампоўванне",
		"Скасувати завантаження",
		"Չեղարկել ներբեռնումը",
		"בטל הורדה",
		"لغو دانلود",
		"डाउनलोड रद्द करें",
		"डाउनलोड रद्द गर्नुहोस्",
		"ยกเลิกดาวน์โหลด",
		"ჩამოტვირთვის გაუქმება",
		"ダウンロードを中止する",
		"取消下載",
		"取消下载",
		"다운로드 취소",
	),
)
# The command that saves the selected messages, in Telegram's words for files
# (lng_context_save_documents_selected) and for photos (lng_context_save_images_selected).
_DOWNLOAD_SELECTED_COMMANDS = frozenset(
	(
		"Atsisiųsti pažymėtus",
		"Auswahl herunterladen",
		"Auswahl speichern",
		"Baixa els seleccionats",
		"Baixar Selecionado",
		"Baixar Selecionados",
		"Desa els seleccionats",
		"Descarcă articolele selectate",
		"Descargar lo seleccionado",
		"Descargar o seleccionado",
		"Download Selected",
		"Download valgte",
		"Enregistrer la sélection",
		"Gardar o seleccionado",
		"Gem valgte",
		"Guardar Selecionado",
		"Guardar lo seleccionado",
		"Hämta valda",
		"Kijelöltek letöltése",
		"Kijelöltek mentése",
		"Laadi valitud alla",
		"Lagre valgte",
		"Last ned valgte",
		"Lataa valitut",
		"Lejupielādēt atlasītos",
		"Lưu đã chọn",
		"Muat Turun Dipilih",
		"Pobierz zaznaczone",
		"Prenesi izbrano",
		"Preuzmi odabrano",
		"Preuzmi označeno",
		"Saglabāt atlasītos",
		"Salva la selezione",
		"Salvar Selecionados",
		"Salvează articolele selectate",
		"Salvesta valitud",
		"Save Selected",
		"Sačuvaj odabrano",
		"Scarica la selezione",
		"Selectie downloaden",
		"Selectie opslaan",
		"Seçileni Kaydet",
		"Seçileni İndir",
		"Seçilənləri endir",
		"Seçilənləri yadda saxla",
		"Shrani izbrano",
		"Simpan Dipilih",
		"Simpan Terpilih",
		"Spara valda",
		"Spremi označeno",
		"Stiahnuť vybrané",
		"Stáhnout vybrané",
		"Tallenna valitut",
		"Tanlanganlarni saqlash",
		"Tanlanganlarni yuklab olish",
		"Télécharger la sélection",
		"Tải về đã chọn",
		"Uložit vybrané",
		"Uložiť vybrané",
		"Unduh Terpilih",
		"Zapisz zaznaczone",
		"Įrašyti pažymėtus",
		"Αποθήκευση επιλεγμένων",
		"Λήψη επιλεγμένων",
		"Завантажити вибране",
		"Запази избраните",
		"Захаваць выбранае",
		"Зберегти вибране",
		"Изтегли избраните",
		"Преузми изабрано",
		"Сачувај изабрано",
		"Скачать выбранные",
		"Сохранить выбранные",
		"Спампаваць выбранае",
		"Таңдалғанды жүктеп алу",
		"Таңдалғанды сақтау",
		"Ներբեռնել ընտրվածները",
		"Պահպանել ընտրվածները",
		"הורד את הנבחרים",
		"שמור את הנבחרים",
		"دانلود موارد انتخاب شده",
		"ذخیره موارد انتخاب شده",
		"चयन गरिएका फाइल डाउनलोड गर्नुहोस्",
		"चयन गरिएका फोटो सेभ गर्नुहोस्",
		"चुनी गई इमेज सहेजें",
		"चुनी गई फ़ाइलें डाउनलोड करें",
		"ดาวน์โหลดรายการที่เลือก",
		"บันทึกรายการที่เลือก",
		"მონიშნულის შენახვა",
		"მონიშნულის ჩამოტვირთვა",
		"下載選取項目",
		"下载选中的",
		"保存选中的",
		"儲存選取項目",
		"選択したダウンロード",
		"選択を保存しました",
		"선택한 내역 다운로드",
		"선택한 내역 저장",
	),
)
# Telegram's own words for "Seen" and "Reply", as its messages showed them.
_learnedSeenTexts: set[str] = set()
_learnedReplyCommands: set[str] = set()
# What it says of the delivery of a message that has been sent, as messages that have
# been read showed it.
_learnedSentTexts: set[str] = set()
# Its own name for the chat with oneself, "Saved Messages", and the senders found there.
_learnedSavedMessages: dict[str, set[str]] = {}
# The message list of the last chat where someone other than the chat itself was
# found to write. Telegram makes a new list for every chat it opens, so the list
# tells a group from a person of the same name, which the window title cannot.
_groupMessageList: Any | None = None
_DIRECTION_MARKS = dict.fromkeys(map(ord, "\u200e\u200f\u2066\u2067\u2068\u2069\u202a\u202b\u202c"))

# How often, and how many times, to look for the context menu of a message.
_MENU_POLL_MS = 50
_MENU_POLLS = 30
# How many times to look whether the focus is back on the message after a menu.
_FOCUS_POLLS = 10
# How long a command with a menu keeps its keys from Telegram, should it fail to end.
_MENU_COMMAND_SECONDS = 10.0
# Presses of a key that follow each other faster than this are one that is held.
_KEY_REPEAT_SECONDS = 0.6
# How many times in a row to look for a chat, or for messages in it, while Telegram
# may still be loading them.
_CHAT_SEARCHES = 3
# How often to look for new messages, how many at the end of the chat to compare,
# and how many can arrive between two looks. More are a part of the chat being loaded.
_MESSAGE_WATCH_MS = 1000
_WATCHED_MESSAGES = 16
_MAX_NEW_MESSAGES = 8
_SENT_SOUND_PATH = os.path.join(
	os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
	"sounds",
	"sent.wav",
)
_MODIFIER_KEYS = (
	winUser.VK_SHIFT,
	winUser.VK_CONTROL,
	winUser.VK_MENU,
	winUser.VK_LWIN,
	winUser.VK_RWIN,
)
# NVDA gets the focus events of a pressed player button, and of the focus put
# back after it, once the command is done. They are kept silent for this long.
_QUIET_PRESS_SECONDS = 0.5
# The reply cell reads "In reply to {name}: {text}". Telegram has no cell for the
# name alone, so the colon after it marks where the quoted message begins.
_REPLY_NAME_END = re.compile(r"[:\uff1a]")
# Telegram's translations of that wording (lng_sr_message_reply_to), taken from
# https://translations.telegram.org/<language>/tdesktop/export. Left Arrow uses
# them to read the name alone; a language missing here keeps Telegram's wording.
_REPLY_WORDINGS = (
	"Atbilde uz ziņu. {name}: {text}",
	"Atsakymas į žinutę ({name}): {text}",
	"Balas kepada {name}: {text}",
	"Ca răspuns lui {name}: {text}",
	"Cavab verilən mesaj\xa0— {name}: {text}",
	"Em resposta a {name}: {text}",
	"En resposta a {name}: {text}",
	"En respuesta a {name}: {text}",
	"En réponse à {name} : {text}",
	"In Reaktion auf {name}: {text}",
	"In reactie op {name}: {text}",
	"In reply to {name}: {text}",
	"In risposta a {name}: {text}",
	"Kao odgovor na {name}: {text}",
	"Membalas {name}: {text}",
	"Odgovor na sporočilo ({name}): {text}",
	"Odpoveď pre {name}: {text}",
	"Odpověď pro {name}: {text}",
	"Som svar til {name}: {text}",
	"Svar til {name}: {text}",
	"Svar till {name}: {text}",
	"Trả lời {name}: {text}",
	"Vastaus käyttäjälle {name}: {text}",
	"Vastus sõnumile, saatja {name}: {text}",
	"Válasz {name} számára: {text}",
	"W odpowiedzi do {name}: {text}",
	"{name} kişisine yanıt olarak: {text}",
	"{name} үшін жауап: {text}",
	"{name} に返信: {text}",
	"{name}ga javob: {text}",
	"{name}लाई जवाफ: {text}",
	"{name}님에게 답장: {text}",
	"Απάντηση σε {name}: {text}",
	"Адказ для {name}: {text}",
	"В отговор на {name}: {text}",
	"Відповідь для {name}: {text}",
	"Као одговор за {name}: {text}",
	"Ответ для {name}: {text}",
	"Ի պատասխան՝ {name}: {text}",
	"בתגובה ל{name}: {text}",
	"در پاسخ به {name}: {text}",
	"ردًا على {name}: {text}",
	"जवाब में — {name}: {text}",
	"ตอบกลับ {name}: {text}",
	"პასუხი\xa0— {name}: {text}",
	"回复 {name}: {text}",
	"回覆 {name}\uff1a{text}",
)


def _replyWordingPattern(wording: str) -> re.Pattern[str]:
	beforeName, rest = wording.split("{name}")
	afterName = rest.removesuffix("{text}")
	return re.compile(
		rf"{re.escape(beforeName)}(?P<name>[^\n]+?){re.escape(afterName)}(?P<text>.*)",
		re.DOTALL,
	)


# The wordings that open with the name fit more text, so they are tried last.
_REPLY_WORDING_PATTERNS = tuple(
	_replyWordingPattern(wording)
	for wording in sorted(_REPLY_WORDINGS, key=lambda wording: wording.index("{name}"), reverse=True)
)
_URL_TRAILING_PUNCTUATION = ".,;:!?\"'\u2026"
_URL_PARTS = re.compile(r"^(?P<scheme>[A-Za-z][\w+.-]*:)(?P<slashes>//)?(?P<authority>[^/?#]*)(?P<rest>.*)$")
# A scheme-less domain is only a link when Telegram would make it one. A path
# settles it; otherwise the last label has to be a top-level domain rather than
# a file extension, since "example.com" and "report.pdf" have the same shape.
_COMMON_TLDS = frozenset(
	"""
	com net org edu gov mil int info biz name pro xyz online site shop store
	tech blog cloud email live news work world dev app ai gg io co me tv cc
	ru de uk fr it es pl nl br jp cn in ua ca au us be ch at se no fi dk cz
	sk hu ro bg hr rs lt lv ee by kz vn th ph my sg nz za eg sa ae pk bd ng
	ke tr kr mx ar id ir il gr pt ly to sh st is ie lu md ge am az uz kg
	""".split(),
)
_messageLinksDialog: Any | None = None
_versionsWindow: Any | None = None


def _safeStringAttribute(obj: object, attribute: str) -> str:
	try:
		value = getattr(obj, attribute)
	except Exception:
		return ""
	return value if isinstance(value, str) else ""


def _normalizedRttiClassName(value: str) -> str:
	"""Return a Windows RTTI class name without its MSVC type prefix."""
	value = value.strip()
	for prefix in _RTTI_CLASS_PREFIXES:
		if value.startswith(prefix):
			return value[len(prefix) :]
	return value


def _normalizedClassName(obj: object) -> str:
	return _normalizedRttiClassName(_safeStringAttribute(obj, "UIAClassName"))


def _isRttiClassChain(value: str) -> bool:
	"""Return whether ``value`` consists only of RTTI class components."""
	if not value:
		return False
	return all(_isRttiClassComponent(component) for component in value.split("."))


def _isRttiClassComponent(component: str) -> bool:
	component = component.strip()
	for prefix in _RTTI_CLASS_PREFIXES:
		if component.startswith(prefix):
			bareName = component[len(prefix) :]
			# Ordinary wording such as "class of 99" is not an RTTI type.
			return bool(bareName) and not any(character.isspace() for character in bareName)
	return False


def _automationId(obj: object) -> str:
	"""Return the classes of a control and its ancestors, which Telegram gives as its AutomationId."""
	return _safeStringAttribute(obj, "UIAAutomationId")


def _automationIdClassNames(automationId: str) -> tuple[str, ...]:
	"""Return Telegram's RTTI class components from a UIA AutomationId."""
	return tuple(
		component.strip().removeprefix("class ").removeprefix("struct ")
		for component in automationId.split(".")
		if component.strip()
	)


def _setObjectName(obj: object, name: str) -> None:
	try:
		obj.name = name
	except Exception:
		pass


def _providerName(obj: object) -> str:
	"""Return Telegram's provider name, excluding RTTI placeholders."""
	try:
		rawName = obj.UIAElement.GetCurrentPropertyValue(UIAHandler.UIA_NamePropertyId)
	except Exception:
		try:
			rawName = obj.UIAElement.CurrentName
		except Exception:
			rawName = ""
	if not isinstance(rawName, str):
		return ""
	rawName = rawName.strip()
	return "" if _isRttiClassChain(rawName) else rawName


def _childObjects(obj: object) -> tuple[object, ...]:
	try:
		children = obj.children
	except Exception:
		return ()
	try:
		return tuple(children) if children else ()
	except Exception:
		return ()


def _suggestionText(obj: object) -> str:
	"""Read a suggestion strip's wording from a bounded set of descendants."""
	parts: list[str] = []
	seen: set[str] = set()
	pending: list[tuple[object, int]] = [(obj, 0)]
	visited = 0
	while pending and visited < _MAX_SUGGESTION_TEXT_NODES:
		node, depth = pending.pop(0)
		visited += 1
		if node is not obj:
			text = _safeStringAttribute(node, "name").strip()
			key = text.casefold()
			if text and not _isRttiClassChain(text) and key not in seen:
				seen.add(key)
				parts.append(text)
		if depth < _MAX_SUGGESTION_TEXT_DEPTH:
			pending.extend((child, depth + 1) for child in _childObjects(node))
	return ", ".join(parts)


def _ownClassName(obj: object, automationClasses: tuple[str, ...]) -> str:
	"""Return the control's class, rather than any ancestor in its ID chain."""
	return _normalizedClassName(obj) or (automationClasses[-1] if automationClasses else "")


def _cleanTelegramControlName(obj: object) -> None:
	"""Fill missing names for known Telegram controls before NVDA speaks."""
	automationId = _automationId(obj)
	providerName = _providerName(obj)

	composerFallback = _COMPOSER_AUTOMATION_ID_NAMES.get(automationId)
	if composerFallback is not None:
		_setObjectName(obj, providerName or composerFallback)
		return

	automationClasses = _automationIdClassNames(automationId)
	if _TOP_BAR_SUGGESTION_CLASS_NAME in automationClasses:
		if _ownClassName(obj, automationClasses) == _TOP_BAR_SUGGESTION_CLASS_NAME:
			fallback = _suggestionText(obj) or _("Telegram suggestion")
		else:
			fallback = _("Dismiss suggestion")
		_setObjectName(obj, providerName or fallback)
		return

	# A real provider name always wins. Only known unnamed menu controls are
	# filled, using the object's own class to avoid naming every menu ancestor.
	if providerName:
		# An NVDA overlay may have dropped the provider's useful cached name.
		_setObjectName(obj, _spokenRowName(obj, providerName))
		return
	menuName = _MAIN_MENU_CLASS_NAMES.get(_ownClassName(obj, automationClasses))
	if menuName is not None:
		_setObjectName(obj, menuName)
		return

	if _isRttiClassChain(_safeStringAttribute(obj, "name").strip()):
		# Announcing the role alone is preferable to spelling a C++ class path.
		_setObjectName(obj, "")


def _automationIdContainsClass(obj: object, className: str) -> bool:
	"""Check one component of Telegram's RTTI-based UIA AutomationId chain."""
	value = _safeStringAttribute(obj, "UIAAutomationId")
	return any(
		component.removeprefix("class ").removeprefix("struct ") == className
		for component in value.split(".")
	)


def _safeRole(obj: object) -> controlTypes.Role | None:
	try:
		role = getattr(obj, "role")
	except Exception:
		return None
	return role if isinstance(role, controlTypes.Role) else None


def _safeStates(obj: object) -> frozenset[controlTypes.State]:
	try:
		states = getattr(obj, "states")
		return frozenset(state for state in states if isinstance(state, controlTypes.State))
	except Exception:
		return frozenset()


def isTelegramChatList(obj: object) -> bool:
	"""Return True for Telegram's chat list, independent of display language."""
	return (
		isinstance(obj, UIA)
		and _safeRole(obj) == controlTypes.Role.LIST
		and _normalizedClassName(obj) == _CHAT_LIST_CLASS_NAME
	)


def isTelegramMainMenuButton(obj: object) -> bool:
	"""Return True for the main menu button in Telegram's dialogs widget."""
	if not isinstance(obj, UIA) or _normalizedClassName(obj) != _ICON_BUTTON_CLASS_NAME:
		return False
	if not _automationIdContainsClass(obj, _DIALOGS_WIDGET_CLASS_NAME):
		return False

	role = _safeRole(obj)
	menuRoles = {
		getattr(controlTypes.Role, "MENUBUTTON", None),
		getattr(controlTypes.Role, "DROPDOWNBUTTON", None),
	}
	if role in menuRoles - {None}:
		return True

	# Some UIA provider versions expose QAccessible::ButtonMenu as a regular
	# button with the has-popup state instead of NVDA's menu-button role.
	hasPopupState = getattr(controlTypes.State, "HASPOPUP", None)
	return (
		role == controlTypes.Role.BUTTON and hasPopupState is not None and hasPopupState in _safeStates(obj)
	)


def _usableElement(value: Any) -> Any | None:
	"""Normalize a provider NULL COM element to ``None``.

	Telegram returns a false-valued COM pointer when a UIA query or raw-tree
	walk has no result. It is not Python ``None``, but every method call on it
	raises ``NULL COM pointer access``. Normalize it before choosing a lookup
	result so a missing sidebar button cannot hide the standard icon button.
	"""
	try:
		return value if value else None
	except Exception:
		return None


def _uiaElement(obj: object) -> Any | None:
	"""Return the raw UIA element for an NVDA object without walking its children."""
	try:
		return _usableElement(getattr(obj, "UIAElement"))
	except Exception:
		return None


def _uiaHandler() -> Any:
	"""Return NVDA's initialized UIA handler with its runtime-only members."""
	return cast(Any, UIAHandler.handler)


def _propertyCondition(client: Any, propertyId: int, value: object) -> Any:
	return client.CreatePropertyCondition(propertyId, value)


def _rttiClassCondition(client: Any, className: str) -> Any:
	"""Match both Qt's current class name and its MSVC RTTI variants."""
	conditions = [
		_propertyCondition(client, UIAHandler.UIA_ClassNamePropertyId, candidate)
		for candidate in (className, f"class {className}", f"struct {className}")
	]
	return client.CreateOrConditionFromArray(conditions)


def _findFirstElement(
	element: Any,
	scope: int,
	conditions: list[Any],
	*,
	useCache: bool = True,
) -> Any | None:
	"""Run one provider-side UIA query instead of expanding NVDA objects recursively."""
	try:
		handler = _uiaHandler()
		client: Any = handler.clientObject
		condition = conditions[0] if len(conditions) == 1 else client.CreateAndConditionFromArray(conditions)
		if not useCache:
			# Telegram's Qt provider can return a BuildCache result whose cached
			# properties are readable but whose current COM pointer is NULL. Such
			# an element can be identified as the menu button yet cannot expose an
			# InvokePattern. Action targets therefore need a live query result.
			return _usableElement(element.FindFirst(scope, condition))
		return _usableElement(
			element.FindFirstBuildCache(
				scope,
				condition,
				handler.baseCacheRequest,
			),
		)
	except Exception:
		return None


def _findAllElements(element: Any, scope: int, conditions: list[Any]) -> tuple[Any, ...]:
	"""Collect every match of one provider-side UIA query, as live elements."""
	try:
		client: Any = _uiaHandler().clientObject
		condition = conditions[0] if len(conditions) == 1 else client.CreateAndConditionFromArray(conditions)
		found = _usableElement(element.FindAll(scope, condition))
		if found is None:
			return ()
		length = found.Length
	except Exception:
		return ()
	elements: list[Any] = []
	for index in range(length):
		try:
			match = _usableElement(found.GetElement(index))
		except Exception:
			continue
		if match is not None:
			elements.append(match)
	return tuple(elements)


def _findTelegramChatList(root: object) -> Any | None:
	element = _uiaElement(root)
	if element is None:
		return None
	try:
		client: Any = _uiaHandler().clientObject
		conditions = [
			_rttiClassCondition(client, _CHAT_LIST_CLASS_NAME),
			_propertyCondition(
				client,
				UIAHandler.UIA_ControlTypePropertyId,
				UIAHandler.UIA_ListControlTypeId,
			),
			_propertyCondition(client, UIAHandler.UIA_IsOffscreenPropertyId, False),
		]
	except Exception:
		return None
	return _findFirstElement(element, UIAHandler.TreeScope_Subtree, conditions)


def _findChatListItem(chatList: Any) -> Any | None:
	"""Prefer the selected chat row, then the first direct chat-list item."""
	try:
		client: Any = _uiaHandler().clientObject
		itemCondition = _propertyCondition(
			client,
			UIAHandler.UIA_ControlTypePropertyId,
			UIAHandler.UIA_ListItemControlTypeId,
		)
		selectedCondition = _propertyCondition(
			client,
			UIAHandler.UIA_SelectionItemIsSelectedPropertyId,
			True,
		)
	except Exception:
		return None
	selected = _findFirstElement(
		chatList,
		UIAHandler.TreeScope_Children,
		[itemCondition, selectedCondition],
	)
	if selected is not None:
		return selected
	return _findFirstElement(
		chatList,
		UIAHandler.TreeScope_Children,
		[itemCondition],
	)


def _findVisibleButtonByClass(
	element: Any,
	className: str,
	*,
	requireDialogsWidget: bool,
) -> Any | None:
	try:
		client: Any = _uiaHandler().clientObject
		conditions = [
			_rttiClassCondition(client, className),
			_propertyCondition(
				client,
				UIAHandler.UIA_ControlTypePropertyId,
				UIAHandler.UIA_ButtonControlTypeId,
			),
			_propertyCondition(client, UIAHandler.UIA_IsOffscreenPropertyId, False),
		]
		if requireDialogsWidget:
			conditions.append(
				client.CreatePropertyConditionEx(
					UIAHandler.UIA_AutomationIdPropertyId,
					_DIALOGS_WIDGET_CLASS_NAME,
					UIAHandler.PropertyConditionFlags_MatchSubstring,
				),
			)
	except Exception:
		return None
	return _findFirstElement(
		element,
		UIAHandler.TreeScope_Subtree,
		conditions,
		useCache=False,
	)


def _findTelegramMainMenuButton(root: object) -> Any | None:
	"""Find Telegram's main-menu button in either supported left-pane layout.

	When the folder sidebar is visible, Telegram hides the dialogs icon button
	and exposes the menu as the first ``Ui::SideBarButton``. Without that
	sidebar, the menu is the first visible ``Ui::IconButton`` in
	``Dialogs::Widget``. Qt maps both menu and ordinary buttons to the same UIA
	control type, so the concrete Telegram class and provider order are needed.
	"""
	element = _uiaElement(root)
	if element is None:
		return None
	sidebarButton = _findVisibleButtonByClass(
		element,
		_SIDEBAR_BUTTON_CLASS_NAME,
		requireDialogsWidget=False,
	)
	if sidebarButton is not None:
		return sidebarButton
	return _findVisibleButtonByClass(
		element,
		_ICON_BUTTON_CLASS_NAME,
		requireDialogsWidget=True,
	)


def _rawElementProperty(element: Any, propertyId: int) -> object | None:
	try:
		return element.GetCurrentPropertyValue(propertyId)
	except Exception:
		return None


def _rawViewWalker() -> Any | None:
	try:
		client: Any = _uiaHandler().clientObject
		return _usableElement(client.RawViewWalker)
	except Exception:
		return None


def _rawNormalizedClassName(element: Any) -> str:
	className = _rawElementProperty(element, UIAHandler.UIA_ClassNamePropertyId)
	return _normalizedRttiClassName(className) if isinstance(className, str) else ""


def _rawAutomationIdClassNames(element: Any) -> tuple[str, ...]:
	"""Return the RTTI class components of a raw element's AutomationId."""
	automationId = _rawElementProperty(element, UIAHandler.UIA_AutomationIdPropertyId)
	if not isinstance(automationId, str):
		return ()
	return tuple(
		className
		for component in automationId.split(".")
		if (className := _normalizedRttiClassName(component))
	)


def _isFirstElementOfClass(element: Any, className: str) -> bool:
	"""Return True when no preceding raw-view sibling shares this class."""
	walker = _rawViewWalker()
	if walker is None:
		return False
	sibling = element
	for _step in range(_MAX_SIBLING_STEPS):
		try:
			sibling = _usableElement(walker.GetPreviousSiblingElement(sibling))
		except Exception:
			return False
		if sibling is None:
			return True
		if _rawNormalizedClassName(sibling) == className:
			# Qt can flatten title-bar and dialogs controls into one raw
			# sibling list. A prior title-bar IconButton does not make the
			# first Dialogs::Widget IconButton a later dialogs button.
			if (
				className != _ICON_BUTTON_CLASS_NAME
				or _DIALOGS_WIDGET_CLASS_NAME in _rawAutomationIdClassNames(sibling)
			):
				return False
	return False


def _rawElementSupportsInvoke(element: Any) -> bool:
	try:
		return element.GetCurrentPattern(UIAHandler.UIA_InvokePatternId) is not None
	except Exception:
		return False


def _isRawTelegramMainMenuButton(element: Any, *, directTopLeftHit: bool = False) -> bool:
	"""Identify the menu button without accepting nearby folder/icon buttons."""
	if (
		_rawElementProperty(element, UIAHandler.UIA_ControlTypePropertyId)
		!= UIAHandler.UIA_ButtonControlTypeId
		or _rawElementProperty(element, UIAHandler.UIA_IsOffscreenPropertyId) is not False
	):
		return False
	className = _rawNormalizedClassName(element)
	automationClasses = _rawAutomationIdClassNames(element)
	if not className:
		# Telegram 7.0.9 can omit both RTTI properties for every UIA object.
		# Only accept such an element when it is the object directly returned
		# from a source-derived top-left sample, never merely a neighbour.
		return directTopLeftHit and not automationClasses and _rawElementSupportsInvoke(element)
	if className not in (_SIDEBAR_BUTTON_CLASS_NAME, _ICON_BUTTON_CLASS_NAME):
		return False
	if any(component in _SCROLLED_CONTAINER_CLASS_NAMES for component in automationClasses):
		return False
	if className == _ICON_BUTTON_CLASS_NAME and _DIALOGS_WIDGET_CLASS_NAME not in automationClasses:
		return False
	return _isFirstElementOfClass(element, className)


def _findTelegramMainMenuButtonFromPoints(root: object) -> Any | None:
	"""Locate Telegram's top-left menu button without a subtree query."""
	try:
		location = root.location
		if location.width <= 0 or location.height <= 0:
			return None
		client: Any = _uiaHandler().clientObject
		walker = client.RawViewWalker
	except Exception:
		return None

	for xOffset in _MAIN_MENU_POINT_X_OFFSETS:
		x = round(location.left + min(xOffset, location.width * 0.25))
		for yOffset in _MAIN_MENU_POINT_Y_OFFSETS:
			y = round(location.top + min(yOffset, location.height * 0.25))
			try:
				element = _usableElement(client.ElementFromPoint(tagPOINT(x, y)))
				for _step in range(_MAX_UIA_PARENT_STEPS):
					if element is None:
						break
					# Telegram constructs the real toggle before its transparent
					# MenuUnderButton hit area, then changes their stacking order.
					# UIA providers have exposed the toggle on either side of that
					# overlay, so inspect both adjacent raw-view siblings.
					candidates = [element]
					try:
						candidates.append(_usableElement(walker.GetPreviousSiblingElement(element)))
					except Exception:
						pass
					try:
						candidates.append(_usableElement(walker.GetNextSiblingElement(element)))
					except Exception:
						pass
					for candidate in candidates:
						if candidate is not None and _isRawTelegramMainMenuButton(
							candidate,
							directTopLeftHit=(candidate is element and yOffset <= 52),
						):
							return candidate
					element = _usableElement(walker.GetParentElement(element))
			except Exception:
				continue
	return None


class _CallPanelButtons(NamedTuple):
	"""Telegram's call controls, resolved from the panel's own button row."""

	answerHangup: Any | None = None
	declineCancel: Any | None = None
	microphone: Any | None = None
	camera: Any | None = None


def _visibleCallButtons(root: object) -> tuple[Any, ...]:
	"""Return the on-screen ``Ui::CallButton`` controls of one Telegram window."""
	element = _uiaElement(root)
	if element is None:
		return ()
	try:
		client: Any = _uiaHandler().clientObject
		conditions = [
			_rttiClassCondition(client, _CALL_BUTTON_CLASS_NAME),
			_propertyCondition(
				client,
				UIAHandler.UIA_ControlTypePropertyId,
				UIAHandler.UIA_ButtonControlTypeId,
			),
			_propertyCondition(client, UIAHandler.UIA_IsOffscreenPropertyId, False),
		]
	except Exception:
		return ()
	return _findAllElements(element, UIAHandler.TreeScope_Subtree, conditions)


def _isDeviceSelectionCorner(element: Any) -> bool:
	"""Return whether this button is the small corner button of another one."""
	walker = _rawViewWalker()
	if walker is None:
		return False
	try:
		parent = _usableElement(walker.GetParentElement(element))
	except Exception:
		return False
	return parent is not None and _rawNormalizedClassName(parent) == _CALL_BUTTON_CLASS_NAME


def _hasDeviceSelectionCorner(element: Any) -> bool:
	"""Return whether this button carries a device-selection corner button.

	Telegram gives exactly two of the call panel's buttons such a corner button:
	the camera and the microphone. It is the only difference between them and
	their neighbours that does not depend on Telegram's display language.
	"""
	try:
		client: Any = _uiaHandler().clientObject
		condition = _rttiClassCondition(client, _CALL_BUTTON_CLASS_NAME)
	except Exception:
		return False
	return (
		_findFirstElement(
			element,
			UIAHandler.TreeScope_Children,
			[condition],
			useCache=False,
		)
		is not None
	)


def _elementLeft(element: Any) -> float | None:
	"""Return a UIA element's screen x position, skipping empty rectangles."""
	rectangle = _rawElementProperty(element, UIAHandler.UIA_BoundingRectanglePropertyId)
	try:
		left, _top, width, _height = rectangle  # type: ignore[misc]
	except Exception:
		return None
	if not isinstance(left, (int, float)) or not isinstance(width, (int, float)) or width <= 0:
		return None
	return float(left)


def _lastButtonLeftOf(
	buttons: list[tuple[float, Any]],
	limit: float | None,
) -> tuple[float | None, Any | None]:
	"""Return the rightmost button of an x-sorted row that starts before ``limit``."""
	for left, element in reversed(buttons):
		if limit is None or left < limit:
			return left, element
	return None, None


def _callPanelButtons(root: object) -> _CallPanelButtons:
	"""Identify Telegram's call controls without reading a translated name.

	Telegram lays its call panel out as
	``Screencast - Camera - Cancel/Decline - Answer/Hangup/Redial - Mute``,
	with the add-people button after the microphone. Every one of them is a
	``Ui::CallButton``, so the camera and the microphone are recognized by
	their device-selection corner button and the rest by their place in that
	row. Camera and the microphone always hide together, so anything but
	exactly two corner buttons - or exactly zero, alongside the three plain
	buttons that remain while a local outgoing call awaits confirmation (a
	cornerless video trigger in the camera's slot, Cancel, and the shared
	Answer/Hangup/Redial button) - is a shape this add-on does not recognize,
	rather than a guess at one.
	"""
	plain: list[tuple[float, Any]] = []
	withCorner: list[tuple[float, Any]] = []
	for element in _visibleCallButtons(root):
		if _isDeviceSelectionCorner(element):
			continue
		left = _elementLeft(element)
		if left is None:
			continue
		(withCorner if _hasDeviceSelectionCorner(element) else plain).append((left, element))
	plain.sort(key=lambda entry: entry[0])
	withCorner.sort(key=lambda entry: entry[0])

	if not withCorner:
		if len(plain) != 3:
			return _CallPanelButtons()
		_videoTrigger, cancel, answerHangup = (element for _left, element in plain)
		return _CallPanelButtons(answerHangup=answerHangup, declineCancel=cancel)
	if len(withCorner) != 2:
		return _CallPanelButtons()
	(cameraLeft, camera), (microphoneLeft, microphone) = withCorner

	answerHangupLeft, answerHangup = _lastButtonLeftOf(plain, microphoneLeft)
	if answerHangupLeft is not None and answerHangupLeft <= cameraLeft:
		# Only screen sharing sits left of the camera; the shared answer button
		# is missing rather than standing there.
		answerHangupLeft, answerHangup = None, None

	declineLeft, declineCancel = (
		_lastButtonLeftOf(plain, answerHangupLeft) if answerHangup is not None else (None, None)
	)
	if declineLeft is not None and declineLeft <= cameraLeft:
		declineCancel = None

	return _CallPanelButtons(
		answerHangup=answerHangup,
		declineCancel=declineCancel,
		microphone=microphone,
		camera=camera,
	)


def _sameUIAElement(left: Any, right: Any) -> bool:
	if left is None or right is None:
		return False
	try:
		client: Any = _uiaHandler().clientObject
		return bool(client.CompareElements(left, right))
	except Exception:
		return False


def _elementName(element: Any) -> str:
	try:
		value = element.cachedName
	except Exception:
		try:
			value = element.GetCurrentPropertyValue(UIAHandler.UIA_NamePropertyId)
		except Exception:
			return ""
	return value if isinstance(value, str) else ""


def _currentName(element: Any) -> str:
	"""Return the name a live element has now."""
	name = _rawElementProperty(element, UIAHandler.UIA_NamePropertyId)
	return name if isinstance(name, str) else ""


def _setElementFocus(element: Any) -> bool:
	try:
		element.SetFocus()
		return True
	except Exception:
		return False


def _invokeElement(element: Any) -> bool:
	try:
		unknown = _usableElement(element.GetCurrentPattern(UIAHandler.UIA_InvokePatternId))
		if unknown is None:
			return False
		pattern = unknown.QueryInterface(IUIAutomationInvokePattern)
		pattern.Invoke()
		return True
	except Exception:
		log.debugWarning("Telegram main-menu InvokePattern failed", exc_info=True)
		return False


def _press(element: Any, done: Callable[[bool], None], *, comeBack: bool = False) -> None:
	"""Press a control, and call done with whether that succeeded.

	On Linux its window has to be in front for that, and comeBack returns to the
	window that was. UI Automation presses it where it is.
	"""
	done(_invokeElement(element))


def _hasLeftButton(button: Any) -> bool:
	"""Return whether the user has moved the focus on from a button that was pressed.

	UI Automation presses it at once, which leaves no time for that.
	"""
	return False


def _pressTakesFocus(obj: object) -> bool:
	"""Return whether obj has the focus only for a command to press it."""
	return False


def _isInForegroundWindow(element: Any) -> bool:
	"""Return whether a control can be pressed where it is. UI Automation needs no window in front."""
	return True


def _foregroundObject() -> object | None:
	try:
		return api.getForegroundObject()
	except Exception:
		return None


def _appName(obj: object) -> str:
	try:
		return obj.appModule.appName.casefold()
	except Exception:
		return ""


def _isTelegramMainWindow(obj: object) -> bool:
	return obj is not None and _normalizedClassName(obj) == _MAIN_WINDOW_CLASS_NAME


def _telegramMainWindow() -> object | None:
	"""Return Telegram's main window even when a same-process popup is in front."""
	root = _foregroundObject()
	if _isTelegramMainWindow(root):
		return root
	appName = _appName(root)
	if not appName:
		# Do not select an unrelated desktop window when the foreground object
		# cannot establish which application owns it.
		return root
	try:
		children = api.getDesktopObject().children
	except Exception:
		return root
	for child in children or ():
		if _isTelegramMainWindow(child) and _appName(child) == appName:
			return child
	return root


def _telegramWindows() -> tuple[object, ...]:
	"""Return Telegram's top-level windows, the foreground one first.

	A Telegram call runs in a window of its own, which the user can leave
	without ending the call, so the call commands cannot search only the window
	that happens to be in front.
	"""
	root = _foregroundObject()
	if root is None:
		return ()
	appName = _appName(root)
	if not appName:
		# Do not search unrelated desktop windows when the foreground object
		# cannot establish which application owns it.
		return (root,)
	windows = [root]
	try:
		children = api.getDesktopObject().children
	except Exception:
		return tuple(windows)
	for child in children or ():
		if child is not root and _appName(child) == appName:
			windows.append(child)
	return tuple(windows)


def _focusObject() -> object | None:
	try:
		return api.getFocusObject()
	except Exception:
		return None


class AppModule(_BaseAppModule):
	"""Label Telegram's unnamed controls.

	The add-on's commands are not defined here. NVDA would then list them in the
	Input Gestures dialog once per class, and the two entries share a category
	and description, so only one of them would survive and stay reassignable.
	``globalPlugins.telegramDesktop.GlobalPlugin`` owns them instead and calls
	the module level functions below.
	"""

	def event_gainFocus(self, obj: object, nextHandler: Any) -> None:
		_cleanTelegramControlName(obj)
		nextHandler()

	def event_focusEntered(self, obj: object, nextHandler: Any) -> None:
		# The menu container is announced as a focus ancestor, not a target.
		_cleanTelegramControlName(obj)
		nextHandler()


def focusChatList() -> None:
	"""Move focus to Telegram's selected chat, or its first chat."""
	root = _foregroundObject()
	chatList = _findTelegramChatList(root) if root is not None else None
	if chatList is None:
		ui.message(_("Chat list not found"))
		return

	target = _findChatListItem(chatList)
	if target is None:
		ui.message(_("Chat list is empty"))
		return

	if _sameUIAElement(target, _uiaElement(_focusObject())):
		name = _elementName(target)
		if name:
			ui.message(name)
		return
	if not _setElementFocus(target):
		ui.message(_("Chat list not found"))


def openMainMenu() -> None:
	"""Invoke Telegram's native main-menu button."""
	root = _telegramMainWindow()
	pointButton = _findTelegramMainMenuButtonFromPoints(root) if root is not None else None
	log.debug("Telegram Alt+M point candidate found: %s", pointButton is not None)
	if pointButton is not None and _invokeElement(pointButton):
		return
	# A sampled element can disappear while Telegram relays out the left pane,
	# or its provider action can fail transiently. Preserve the established
	# subtree lookup as a real execution fallback, not just a lookup fallback.
	fallbackButton = _findTelegramMainMenuButton(root) if root is not None else None
	log.debug("Telegram Alt+M subtree candidate found: %s", fallbackButton is not None)

	def pressed(succeeded: bool) -> None:
		if not succeeded:
			ui.message(_("Main menu is not available"))

	if fallbackButton is None:
		pressed(False)
	else:
		_press(fallbackButton, pressed)


def _telegramCallPanel() -> _CallPanelButtons:
	"""Return the call controls of whichever Telegram window is showing a call."""
	for window in _telegramWindows():
		buttons = _callPanelButtons(window)
		if buttons.answerHangup is not None or buttons.microphone is not None:
			return buttons
	return _CallPanelButtons()


def _pressCallButton(button: Any | None, failure: str) -> None:
	"""Press a call control, reporting the action in Telegram's own wording.

	Each of these buttons is named after what pressing it does, so the name is
	read before the button is pressed. Reading it afterwards would race
	Telegram's own update of that name.
	"""
	if button is None:
		ui.message(failure)
		return
	name = _elementName(button)

	def pressed(succeeded: bool) -> None:
		text = name if succeeded else failure
		if not succeeded and not _isInForegroundWindow(button):
			# Translators: Reported on Linux when a call command cannot bring the window of the call to the front.
			text = _("Switch to the call window first")
		if text:
			ui.message(text)

	_press(button, pressed, comeBack=True)


def answerCall() -> None:
	"""Accept the call Telegram is ringing for."""
	buttons = _telegramCallPanel()
	# Telegram shares one button between answering and hanging up, and its
	# Cancel button (a pending outgoing call, or a busy redial offer) sits in
	# the same slot as Decline, so a neighbour alone does not prove there is a
	# ringing call to answer. While a local outgoing call awaits confirmation,
	# Telegram also replaces the camera with a cornerless "Start call" trigger
	# and hides the microphone button - requiring the microphone too keeps
	# this command from placing that pending call instead of reporting there
	# is nothing to answer.
	isRinging = buttons.declineCancel is not None and buttons.microphone is not None
	_pressCallButton(buttons.answerHangup if isRinging else None, _("No incoming call"))


def endCall() -> None:
	"""Decline the incoming Telegram call, or end the call in progress."""
	buttons = _telegramCallPanel()
	# While a call rings, the shared button answers it, so the separate decline
	# button is the one that hangs up.
	target = buttons.declineCancel if buttons.declineCancel is not None else buttons.answerHangup
	_pressCallButton(target, _("Not in a call"))


def toggleCallMicrophone() -> None:
	"""Mute or unmute the microphone in Telegram's call."""
	_pressCallButton(_telegramCallPanel().microphone, _("Not in a call"))


def toggleCallCamera() -> None:
	"""Turn the camera on or off in Telegram's call."""
	_pressCallButton(_telegramCallPanel().camera, _("Not in a call"))


def _findByAutomationId(
	controlTypeId: int,
	matches: Callable[[tuple[str, ...]], bool],
	*,
	rightmost: bool = False,
) -> Any | None:
	"""Find a visible control of the foreground window by its AutomationId.

	Telegram makes that identifier from the classes of the control and its
	ancestors, so it is the same in every display language. The control type
	keeps the number of identifiers to compare small.
	"""
	element = _uiaElement(_foregroundObject())
	if element is None:
		return None
	try:
		client: Any = _uiaHandler().clientObject
		conditions = [
			_propertyCondition(client, UIAHandler.UIA_ControlTypePropertyId, controlTypeId),
			_propertyCondition(client, UIAHandler.UIA_IsOffscreenPropertyId, False),
		]
	except Exception:
		return None
	found = [
		candidate
		for candidate in _findAllElements(element, UIAHandler.TreeScope_Subtree, conditions)
		if matches(_rawAutomationIdClassNames(candidate))
	]
	if rightmost:
		found.sort(key=lambda candidate: _elementLeft(candidate) or 0.0, reverse=True)
	return found[0] if found else None


def _selectedChild(element: Any) -> Any | None:
	try:
		condition = _propertyCondition(
			_uiaHandler().clientObject,
			UIAHandler.UIA_SelectionItemIsSelectedPropertyId,
			True,
		)
	except Exception:
		return None
	return _findFirstElement(element, UIAHandler.TreeScope_Children, [condition], useCache=False)


def _findMessageList() -> Any | None:
	return _findByAutomationId(
		UIAHandler.UIA_ListControlTypeId,
		lambda classes: bool(classes) and classes[-1] in _MESSAGE_LIST_CLASS_NAMES,
	)


def focusMessageList() -> None:
	"""Move focus to the messages of the open chat, where Telegram last had it."""
	messages = _findMessageList()
	if messages is None or not _setElementFocus(messages):
		# Translators: Reported when no chat is open in Telegram.
		ui.message(_("Message list not found"))


def _findChatFolders() -> Any | None:
	return _findByAutomationId(
		UIAHandler.UIA_ListControlTypeId,
		lambda classes: bool(classes) and classes[-1].endswith("::TabListLayout"),
	)


def focusChatFolders() -> None:
	"""Move focus to the selected chat folder in Telegram's side bar."""
	folders = _findChatFolders()
	# Telegram passes focus given to the list itself on to the selected folder.
	target = (_selectedChild(folders) or folders) if folders is not None else None
	if target is None or not _setElementFocus(target):
		# Translators: Reported when Telegram does not show chat folders in a side bar.
		ui.message(_("Chat folder list not found"))


def _isMessageInput(classes: tuple[str, ...]) -> bool:
	# The search fields and dialogs have an input field too, outside the chat views.
	return classes[-2:] == ("Ui::InputField", "Ui::InputField::Inner") and any(
		className == "HistoryWidget" or className.startswith("HistoryView::") for className in classes
	)


def _findMessageInput() -> Any | None:
	return _findByAutomationId(UIAHandler.UIA_EditControlTypeId, _isMessageInput)


def focusMessageInput() -> None:
	"""Move focus to the field where a message is written."""
	field = _findMessageInput()
	if field is None or not _setElementFocus(field):
		# Translators: Reported when the open Telegram chat has no field to write a message in.
		ui.message(_("Message input field not found"))


class _QuietPress(NamedTuple):
	"""A player button pressed by a command, and the focus to put back after it."""

	button: Any
	focus: Any | None
	until: float


_quietPress: _QuietPress | None = None
_menuCommand: object | None = None
_menuCommandUntil = 0.0
# The message on which a key for its file was last pressed, the command of the key, and when.
_lastFileKey: tuple[Any, Any, float] = (None, None, 0.0)


def _pressKeepingFocus(button: Any, announcement: Callable[[], str]) -> None:
	"""Press a player button and report it, leaving focus where it was.

	Telegram moves focus to a button it presses, so focus is put back at once,
	and ``silencesFocus`` keeps both moves from being announced.
	"""
	global _quietPress
	focus = _uiaElement(_focusObject())
	window = _foregroundObject()
	last = _quietPress
	if (
		last is not None
		and _sameUIAElement(focus, last.button)
		and (time.monotonic() <= last.until or _pressTakesFocus(focus))
	):
		# The last command has not put the focus back yet, so this one has to.
		focus = last.focus
	_quietPress = _QuietPress(button, focus, time.monotonic() + _QUIET_PRESS_SECONDS)

	def pressed(succeeded: bool) -> None:
		global _quietPress
		if not succeeded:
			_quietPress = None
			# Translators: Reported when neither a voice message nor music is playing in Telegram.
			ui.message(_("Nothing is playing right now"))
			return
		text = announcement()
		if _hasLeftButton(button) or _foregroundObject() != window:
			_quietPress = None
		else:
			_quietPress = _QuietPress(button, focus, time.monotonic() + _QUIET_PRESS_SECONDS)
			if focus is not None:
				_setElementFocus(focus)
		if text:
			ui.message(text)

	_press(button, pressed)


def silencesFocus(obj: object, *, entered: bool = False) -> bool:
	"""Return whether a focus event comes from one of this add-on's own commands."""
	if _menuCommand is not None and _safeRole(obj) in (
		controlTypes.Role.MENUITEM,
		controlTypes.Role.POPUPMENU,
		controlTypes.Role.MENU,
	):
		# The context menu a command opened, which closes again at once.
		return True
	if _pressTakesFocus(obj):
		return True
	press = _quietPress
	if press is None or time.monotonic() > press.until:
		return False
	if entered:
		return True
	element = _uiaElement(obj)
	return _sameUIAElement(element, press.button) or _sameUIAElement(element, press.focus)


def _findSpeedButton() -> Any | None:
	return _findByAutomationId(
		UIAHandler.UIA_ButtonControlTypeId,
		lambda classes: classes[-1:] == ("Media::Player::SpeedButton",),
	)


def _findPlayerCloseButton() -> Any | None:
	# Play, previous and next are the player's own buttons too, on its left.
	return _findByAutomationId(
		UIAHandler.UIA_ButtonControlTypeId,
		lambda classes: classes[-2:] == ("Media::Player::Widget", "Ui::IconButton"),
		rightmost=True,
	)


def changePlaybackSpeed() -> None:
	"""Switch the playback speed, and report it in Telegram's own wording."""
	button = _findSpeedButton()
	if button is None:
		ui.message(_("Nothing is playing right now"))
		return
	_pressKeepingFocus(button, lambda: _currentName(button))


def closePlayer() -> None:
	"""Close the player of voice messages and music."""
	button = _findPlayerCloseButton()
	if button is None:
		ui.message(_("Nothing is playing right now"))
		return
	# Translators: Reported when a command closes Telegram's player of voice messages and music.
	_pressKeepingFocus(button, lambda: _("The audio player has been closed"))


def _normalizedCommand(text: str) -> str:
	"""Return a menu command without direction marks, shortcut and case."""
	command = text.translate(_DIRECTION_MARKS).partition("\t")[0]
	# Some translations have a no-break space.
	return " ".join(command.split()).casefold()


def _normalizedCommands(names: Iterable[str]) -> frozenset[str]:
	return frozenset(map(_normalizedCommand, names))


def _foregroundProcessID() -> int:
	"""Return the process Windows has in the foreground now, or 0 between two windows.

	NVDA's own foreground object can lag behind while the user switches windows.
	"""
	return winUser.getWindowThreadProcessID(winUser.getForegroundWindow())[0]


def _openMenuItems(processID: int) -> tuple[Any, ...]:
	"""Return the items of this process's open context menu, or nothing while it opens."""
	focus = _focusObject()
	menus: list[Any] = []
	try:
		client: Any = _uiaHandler().clientObject
		menuCondition = _propertyCondition(
			client,
			UIAHandler.UIA_ControlTypePropertyId,
			UIAHandler.UIA_MenuControlTypeId,
		)
		itemCondition = _propertyCondition(
			client,
			UIAHandler.UIA_ControlTypePropertyId,
			UIAHandler.UIA_MenuItemControlTypeId,
		)
		if _safeRole(focus) == controlTypes.Role.MENUITEM and getattr(focus, "processID", None) == processID:
			menus.append(_usableElement(client.RawViewWalker.GetParentElement(_uiaElement(focus))))
		# The menu is a window of its own.
		processCondition = _propertyCondition(
			client,
			UIAHandler.UIA_ProcessIdPropertyId,
			processID,
		)
		menus.append(
			_findFirstElement(
				client.GetRootElement(),
				UIAHandler.TreeScope_Children,
				[processCondition, menuCondition],
				useCache=False,
			),
		)
	except Exception:
		log.debugWarning("Telegram context menu could not be searched", exc_info=True)
		return ()
	for menu in menus:
		if menu is not None:
			items = _findAllElements(menu, UIAHandler.TreeScope_Subtree, [itemCondition])
			if items:
				return items
	return ()


def _startMenuCommand() -> object:
	"""Make this the command that works with a menu, in place of an earlier one."""
	global _menuCommand, _menuCommandUntil
	_menuCommand = object()
	_menuCommandUntil = time.monotonic() + _MENU_COMMAND_SECONDS
	return _menuCommand


def _isMenuCommandRunning() -> bool:
	return _menuCommand is not None and time.monotonic() < _menuCommandUntil


def _openMessageMenu(
	processID: int,
	choose: Callable[[dict[str, Any]], Any | None],
	done: Callable[[bool], None],
) -> None:
	"""Open the context menu of the focused message and press the item that choose returns.

	Choose gets the items by their normalized names. Done gets whether an item was
	pressed; without one, the menu has been closed. The menu opens a moment later.
	If the user has left Telegram by then, the command is dropped without a call to
	done, so that nothing is pressed in another application.
	"""
	command = _startMenuCommand()

	def finish(succeeded: bool) -> None:
		if _menuCommand is not command:
			return
		# The menu's last focus events can come after it closed.
		core.callLater(_MENU_POLL_MS, release)
		done(succeeded)

	def release() -> None:
		global _menuCommand
		if _menuCommand is command:
			_menuCommand = None

	def poll(remaining: int) -> None:
		if _menuCommand is not command:
			return
		if _foregroundProcessID() not in (0, processID):
			release()
			return
		items = _openMenuItems(processID)
		if not items:
			if remaining > 1:
				core.callLater(_MENU_POLL_MS, poll, remaining - 1)
			else:
				finish(False)
			return
		commands: dict[str, Any] = {}
		for item in items:
			commands.setdefault(_normalizedCommand(_currentName(item)), item)
		chosen = choose(commands)
		if chosen is not None:
			# A menu item is pressed at once on every platform.
			_press(chosen, finish)
		else:
			_closeMenu(processID, lambda: finish(False))

	KeyboardInputGesture.fromName("applications").send()
	core.callLater(_MENU_POLL_MS, poll, _MENU_POLLS)


def _closeMenu(processID: int, done: Callable[[], None]) -> None:
	"""Close the open context menu, and call done once it is gone."""

	def poll(remaining: int) -> None:
		if remaining and _openMenuItems(processID):
			core.callLater(_MENU_POLL_MS, poll, remaining - 1)
		else:
			done()

	if _foregroundProcessID() == processID:
		KeyboardInputGesture.fromName("escape").send()
	core.callLater(_MENU_POLL_MS, poll, _MENU_POLLS)


def _menuChoice(names: Iterable[str]) -> Callable[[dict[str, Any]], Any | None]:
	"""Return what chooses the item with one of these names from a menu."""
	wanted = _normalizedCommands(names)
	return lambda commands: next((item for name, item in commands.items() if name in wanted), None)


def _runMenuCommand(names: Iterable[str], failure: str) -> None:
	"""Choose a command from the context menu of the focused message."""

	def done(succeeded: bool) -> None:
		if not succeeded:
			ui.message(failure)

	_openMessageMenu(cast(Any, _focusObject()).processID, _menuChoice(names), done)


def replyToMessage() -> bool:
	"""Reply to the focused message. Returns False when focus is not on one."""
	if not isOnMessage():
		return False
	# Translators: Reported when the focused Telegram message cannot be replied to.
	_runMenuCommand(_REPLY_COMMANDS | _learnedReplyCommands, _("Unable to reply to this message"))
	return True


def canEditMessage() -> bool:
	"""Return whether Backspace edits the focused message.

	While messages are selected, Telegram deletes them with Backspace.
	"""
	if not isOnMessage():
		return False
	return not _hasSelection(_focusObject())


def _isSelected(message: object) -> bool:
	return controlTypes.State.SELECTED in _safeStates(message)


def _hasSelection(message: object) -> bool:
	"""Return whether this message or another one of its chat is selected."""
	if _isSelected(message):
		return True
	messages = _messageListOf(message)
	return messages is not None and _selectedChild(messages) is not None


def editMessage() -> bool:
	"""Edit the focused message. Returns False when Backspace is not this add-on's."""
	if not canEditMessage():
		return False
	# Translators: Reported when the focused Telegram message cannot be edited.
	_runMenuCommand(_EDIT_COMMANDS, _("Unable to edit this message"))
	return True


def _keepsKeysFromMenu() -> bool:
	"""Return whether a held key could reach the menu that a command opens, where Space presses an item."""
	return _isMenuCommandRunning() and (
		isOnMessage() or _safeRole(_focusObject()) in (controlTypes.Role.MENUITEM, controlTypes.Role.POPUPMENU)
	)


def _runFileCommand(action: Callable[[Any], None]) -> None:
	"""Start a command for the file of the focused message, but only once for a key that is held."""
	global _lastFileKey
	now = time.monotonic()
	message, lastAction, pressed = _lastFileKey
	focus = _uiaElement(_focusObject())
	isRepeated = (
		action is lastAction and now - pressed < _KEY_REPEAT_SECONDS and _sameUIAElement(focus, message)
	)
	if _isMenuCommandRunning():
		# The focus can be in the menu now.
		if action is lastAction:
			_lastFileKey = (message, action, now)
		return
	_lastFileKey = (focus, action, now)
	if not isRepeated:
		_whenKeysAreReleased(action)


def canSaveMessageFile() -> bool:
	"""Return whether Ctrl+S saves what is in the focused message.

	It does on a file, a video, a recording and a photo. Anywhere else, Telegram
	stashes the draft with it. While messages are selected it saves all of them,
	so then the focused one has to be among them.
	"""
	if _keepsKeysFromMenu():
		return True
	if not isOnMessage():
		return False
	message = _focusObject()
	cells = _rowCells(message)
	return (_DOWNLOAD_CELL_AUTOMATION_ID in cells or _DIMENSIONS_CELL_AUTOMATION_ID in cells) and (
		_isSelected(message) or not _hasSelection(message)
	)


def saveMessageFile() -> bool:
	"""Save the files or photos of the focused message. Returns False when Ctrl+S is not this add-on's."""
	if not canSaveMessageFile():
		return False
	_runFileCommand(_saveMessage)
	return True


def canShowMessageFile() -> bool:
	"""Return whether Space downloads the file of the focused message or shows it in its folder.

	Telegram plays recordings, music and other audio with Space, and selects with it
	while messages are selected. On any other file it does nothing.
	"""
	if _keepsKeysFromMenu():
		return True
	if not isOnMessage():
		return False
	message = _focusObject()
	if not _hasUIA:
		# Qt often exposes only a generic widget ID on Linux. Leave Space to Telegram then.
		listId = _safeStringAttribute(_messageListOf(message), "accessibleId")
		if _NEW_MESSAGE_LIST_CLASS_NAME not in _automationIdClassNames(listId):
			return False
	elif _automationIdContainsClass(message, _CLASSIC_MESSAGE_LIST_CLASS_NAME):
		# The menu of the classic view does not tell whether a file has been downloaded.
		return False
	cells = _rowCells(message)
	fileName = cells.get(_FILE_NAME_CELL_AUTOMATION_ID)
	if not fileName or _DOWNLOAD_CELL_AUTOMATION_ID not in cells:
		return False
	extension = fileName.rpartition(".")[2].casefold()
	# Only a video or a picture has dimensions.
	mayBeAudio = extension in _AUDIO_FILE_EXTENSIONS or extension in _VIDEO_FILE_EXTENSIONS
	if mayBeAudio and _DIMENSIONS_CELL_AUTOMATION_ID not in cells:
		return False
	return not _hasSelection(message)


def showMessageFile() -> bool:
	"""Show the file of the focused message in its folder, or download it first.

	Returns False when Space is not this add-on's.
	"""
	if not canShowMessageFile():
		return False
	_runFileCommand(_showMessageFile)
	return True


def _showMessageFile(message: Any) -> None:
	chooseShow = _menuChoice(_SHOW_IN_FOLDER_COMMANDS)
	chooseCancel = _menuChoice(_CANCEL_DOWNLOAD_COMMANDS)
	isDownloading = False

	def choose(commands: dict[str, Any]) -> Any | None:
		nonlocal isDownloading
		isDownloading = chooseCancel(commands) is not None
		return chooseShow(commands)

	def done(succeeded: bool) -> None:
		if succeeded:
			return
		if isDownloading:
			# Translators: Reported when the file of a Telegram message is still being downloaded.
			ui.message(_("Still downloading"))
		elif _hasUIA:
			_saveMessage(message)
		else:
			# Linux does not tell the classic view, whose menu never has this command,
			# from the new one, so the file can have been downloaded already.
			# Translators: Reported on Linux when Telegram does not offer to show a file in its folder.
			ui.message(_("Telegram cannot show this file. Press Control+S to download it"))

	_openMessageMenu(message.processID, choose, done)


def _whenKeysAreReleased(action: Callable[[Any], None]) -> None:
	"""Call action with the focused message once no modifier key is held.

	With one, the keys that the action sends would be other shortcuts.
	"""
	message = cast(Any, _focusObject())
	command = _startMenuCommand()

	def poll(remaining: int) -> None:
		global _menuCommand
		if _menuCommand is not command:
			return
		_menuCommand = None
		if not _isFocused(message):
			return
		# Linda has only the latter.
		getKeyState = getattr(winUser, "getAsyncKeyState", winUser.getKeyState)
		if not any(getKeyState(key) & 0x8000 for key in _MODIFIER_KEYS):
			action(message)
		elif remaining > 1:
			_menuCommand = command
			core.callLater(_MENU_POLL_MS, poll, remaining - 1)

	poll(_MENU_POLLS)


def _isFocused(message: Any) -> bool:
	"""Return whether keys go to this message, and not to an open menu, where Space would press an item."""
	return (
		_foregroundProcessID() == message.processID
		and _sameUIAElement(_uiaElement(_focusObject()), _uiaElement(message))
		and not _openMenuItems(message.processID)
	)


def _isLeftInClosedMenu(processID: int) -> bool:
	"""Return whether NVDA has the focus in a menu that is gone, as no other control has taken it since."""
	return (
		_foregroundProcessID() == processID
		and _safeRole(_focusObject()) in (controlTypes.Role.MENUITEM, controlTypes.Role.POPUPMENU)
		and not _openMenuItems(processID)
	)


def _whenFocused(message: Any, action: Callable[[], None], failed: Callable[[], None]) -> None:
	"""Call action once a menu that has closed has given the focus back to this message, or failed."""
	command = _menuCommand

	def poll(remaining: int) -> None:
		if _menuCommand is not command:
			return
		if _isFocused(message):
			action()
		elif remaining > 1:
			core.callLater(_MENU_POLL_MS, poll, remaining - 1)
		elif _isLeftInClosedMenu(message.processID):
			action()
		else:
			failed()

	poll(_FOCUS_POLLS)


def _saveMessage(message: Any) -> None:
	"""Save everything in a message, by selecting it and choosing Telegram's command for that.

	Telegram's menu for a message has no command for a photo, and only one for the
	first of several files, unless the mouse is on them. The menu of the selection
	has one for all of them, and Ctrl+Space selects all the files of a message.
	Telegram ends the selection when it starts saving.
	"""
	processID: int = message.processID
	wasSelected = _isSelected(message)
	command = _startMenuCommand()

	def fail() -> None:
		global _menuCommand
		if _menuCommand is command:
			_menuCommand = None
		# Translators: Reported when the file or photo in the focused Telegram message cannot be saved.
		ui.message(_("Unable to save the file in this message"))

	def openMenu(remaining: int) -> None:
		if _menuCommand is not command:
			return
		if _isSelected(message):
			if _isFocused(message) or _isLeftInClosedMenu(processID):
				_openMessageMenu(processID, _menuChoice(_DOWNLOAD_SELECTED_COMMANDS), done)
			else:
				fail()
		elif remaining > 1:
			core.callLater(_MENU_POLL_MS, openMenu, remaining - 1)
		elif _openMenuItems(processID):
			# While Telegram highlights a message, Ctrl+Space opens the menu of that one.
			_closeMenu(processID, fail)
		else:
			fail()

	def done(succeeded: bool) -> None:
		nonlocal command
		if succeeded:
			# Translators: Reported when Telegram starts to save the files or photos of a message.
			ui.message(_("Downloading"))
			return
		if wasSelected or not _isSelected(message):
			fail()
		else:
			# The command with the menu is over, and this goes on.
			command = _startMenuCommand()
			_whenFocused(message, undo, fail)

	def undo() -> None:
		KeyboardInputGesture.fromName("control+space").send()
		fail()

	def select() -> None:
		if not wasSelected:
			KeyboardInputGesture.fromName("control+space").send()
		openMenu(_MENU_POLLS)

	_whenFocused(message, select, fail)


def isTelegramMessage(obj: object) -> bool:
	"""Return True for a message row in Telegram's chat history."""
	if _safeRole(obj) != controlTypes.Role.LISTITEM:
		return False
	ancestor = obj
	seen: set[int] = set()
	for _step in range(_MAX_UIA_PARENT_STEPS):
		try:
			ancestor = getattr(ancestor, "parent")
		except Exception:
			return False
		if ancestor is None or id(ancestor) in seen:
			return False
		seen.add(id(ancestor))
		if any(_automationIdContainsClass(ancestor, className) for className in _MESSAGE_LIST_CLASS_NAMES):
			return True
	return False


def _isMessageRow(obj: object) -> bool:
	"""Return True for a message row, judged from the row alone.

	A row carries its list's AutomationId, so unlike ``isTelegramMessage`` this
	needs no walk up the tree. It runs on every focus change and every Left
	Arrow press in Telegram.
	"""
	return _safeRole(obj) == controlTypes.Role.LISTITEM and any(
		_automationIdContainsClass(obj, className) for className in _MESSAGE_LIST_CLASS_NAMES
	)


def _setting(key: str) -> Any:
	try:
		return config.conf[CONFIG_SECTION][key]
	except Exception:
		# The global plug-in registers the settings; without it, keep the defaults.
		return _SETTING_DEFAULTS[key]


def _isChatRow(obj: object) -> bool:
	"""Return True for a row of the chat list, judged from the row alone."""
	return _safeRole(obj) == controlTypes.Role.LISTITEM and _automationIdContainsClass(
		obj,
		_CHAT_LIST_CLASS_NAME,
	)


def _isNamedList(obj: object) -> bool:
	"""Return True for the chat list or a message list itself."""
	return _safeRole(obj) == controlTypes.Role.LIST and any(
		_automationIdContainsClass(obj, className)
		for className in (_CHAT_LIST_CLASS_NAME, *_MESSAGE_LIST_CLASS_NAMES)
	)


def _learnTelegramWords(identifier: str, text: str, label: str) -> None:
	"""Learn "Seen" and "Reply" in Telegram's language from the label of a cell.

	Telegram labels the read state "Seen" whatever it says, so a message that has
	been read shows its label as its text. A reply is labelled "Reply".
	"""
	if identifier == _SEEN_CELL_AUTOMATION_ID and text == label:
		_learnedSeenTexts.add(text)
	elif identifier == _REPLY_CELL_AUTOMATION_ID and label:
		_learnedReplyCommands.add(label)


def _isSeenText(text: str) -> bool:
	return text in _learnedSeenTexts or text in _SEEN_TEXTS


def _cellTexts(obj: object) -> Iterator[tuple[str, str, str]]:
	"""Yield the identifier, the text and the label of each cell of a message or chat.

	All of them come from one request, as this runs whenever focus moves to a row.
	"""
	element = _uiaElement(obj)
	if element is None:
		return
	request = _uiaHandler().clientObject.CreateCacheRequest()
	request.AddProperty(UIAHandler.UIA_NamePropertyId)
	request.AddProperty(UIAHandler.UIA_AutomationIdPropertyId)
	request.AddProperty(UIAHandler.UIA_FullDescriptionPropertyId)
	request.TreeScope = UIAHandler.TreeScope_Children
	# The cells are only read, so no live reference to them is needed.
	request.AutomationElementMode = UIAHandler.AutomationElementMode_None
	children = _usableElement(element.BuildUpdatedCache(request).GetCachedChildren())
	for index in range(children.Length if children is not None else 0):
		cell = children.GetElement(index)
		yield (
			cell.GetCachedPropertyValue(UIAHandler.UIA_AutomationIdPropertyId),
			cell.GetCachedPropertyValue(UIAHandler.UIA_NamePropertyId),
			cell.GetCachedPropertyValue(UIAHandler.UIA_FullDescriptionPropertyId),
		)


def _rowCells(obj: object) -> dict[str, str]:
	"""Return the parts of a message or chat by the identifier of their cells."""
	cells: dict[str, str] = {}
	labels: list[str] = []
	try:
		for identifier, text, label in _cellTexts(obj):
			if not identifier and isinstance(text, str):
				labels.append(text)
			elif isinstance(identifier, str) and isinstance(text, str) and text:
				cells.setdefault(identifier, text)
				if isinstance(label, str):
					_learnTelegramWords(identifier, text, label)
	except Exception:
		log.debugWarning("Telegram row cells could not be read", exc_info=True)
	cells = cells or _cellsFromLabels(_providerName(obj), labels)
	delivery = cells.get(_DELIVERY_CELL_AUTOMATION_ID)
	if delivery and _isSeenText(cells.get(_SEEN_CELL_AUTOMATION_ID, "")):
		# Telegram calls no message of the user's own "Seen" before it has been sent.
		_learnedSentTexts.add(delivery)
	return cells


def _cellsFromLabels(name: str, labels: list[str]) -> dict[str, str]:
	"""Return the first parts of a message from its name, for Telegram before 7.5.4.

	Its cells hold only their labels: "Seen", "Sender", "Reply" and so on. Each
	of the first ones has a line of the name. A quoted message can have several
	lines, and so can the reply itself, so where the quote may go on it is given
	as "quote" instead, which is only good for reading it alone.
	"""
	lines = name.split("\n")
	# A message has at least a sender, a content, a delivery state and a time, unlike a service message or a chat.
	if len(labels) < 4 or len(lines) < 3:
		return {}
	cells: dict[str, str] = {}
	isOwn = _isSeenText(labels[0])
	if isOwn:
		cells[_SEEN_CELL_AUTOMATION_ID] = lines[0]
	cells[_SENDER_CELL_AUTOMATION_ID] = lines[isOwn]
	# After the sender there can be the bot that a message was sent with.
	for index, label in enumerate(labels[: isOwn + 3]):
		if index > isOwn and label in _REPLY_COMMANDS and index < len(lines) - 2:
			isWhole = len(lines) - index == 3
			cells[_REPLY_CELL_AUTOMATION_ID if isWhole else "quote"] = lines[index]
			cells[_DELIVERY_CELL_AUTOMATION_ID] = lines[-1].partition(" ")[0]
	return cells


def _splitReply(reply: str) -> tuple[str, str]:
	"""Split Telegram's reply text into who is answered and the original message.

	Where a translation has no colon to split at, all of it is the original.
	"""
	nameEnd = _REPLY_NAME_END.search(reply)
	if nameEnd is None:
		return "", reply
	return reply[: nameEnd.start()].rstrip(), reply[nameEnd.end() :].strip()


def _originalMessage(original: str) -> str:
	# Translators: The message a Telegram reply answers, read after the reply itself.
	# {text} is that message.
	return _("Original message: {text}").format(text=original)


def _beforeStatusLine(cells: dict[str, str], name: str) -> int:
	"""Return where the line with a message's delivery state and time starts.

	Only a line of reactions can follow it, so it is the last line that opens
	with the delivery state. Without one, the end of the name is returned.
	"""
	delivery = cells.get(_DELIVERY_CELL_AUTOMATION_ID)
	position = name.rfind(f"\n{delivery} ") if delivery else -1
	return position if position >= 0 else len(name)


def _readReply(cells: dict[str, str], name: str) -> str:
	"""Read a reply in the way chosen in the settings.

	Telegram reads the whole original message before the reply itself.
	"""
	reading = _setting(REPLY_READING)
	reply = cells.get(_REPLY_CELL_AUTOMATION_ID)
	if reading == REPLY_READING_TELEGRAM or not reply:
		return name
	answered, original = _splitReply(reply)
	if reading == REPLY_READING_UNIGRAM and not answered:
		return name
	# The message's name holds the reply cell's text on lines of its own.
	before, found, after = f"\n{name}\n".partition(f"\n{reply}\n")
	if not found:
		return name
	after = f"\n{after[:-1]}" if after else ""
	if reading == REPLY_READING_LINE_MR and original:
		position = _beforeStatusLine(cells, after)
		after = f"{after[:position]}\n{_originalMessage(original)}{after[position:]}"
	if answered:
		before = f"{before}\n{answered}"
	return f"{before}{after}"[1:]


def _windowTitle() -> str:
	return winUser.getWindowText(cast(Any, _foregroundObject()).windowHandle) or ""


def _chatTitle() -> str:
	"""Return the title of the foreground window, which names the open chat.

	Telegram titles its window "(3) {chat} \u2013 (12)", where either count may be
	missing, or "{chat} @ {account} (12)" when several accounts are signed in.
	Windows keeps the title, so Telegram is not asked for it.
	"""
	try:
		title = _windowTitle()
	except Exception:
		return ""
	return re.sub(r"^\(\d+\) ", "", title.translate(_DIRECTION_MARKS).strip())


def _chatRowsWith(chatList: Any, text: str) -> tuple[Any, ...]:
	"""Return the rows of a chat list with this text in their names."""
	condition = _uiaHandler().clientObject.CreatePropertyConditionEx(
		UIAHandler.UIA_NamePropertyId,
		text,
		UIAHandler.PropertyConditionFlags_MatchSubstring,
	)
	return _findAllElements(chatList, UIAHandler.TreeScope_Children, [condition])


def _namesOfChatsOfType(chatType: str) -> set[str]:
	"""Return the names of the chats that the chat list says are of this type.

	A chat can have a window of its own, so the list of any Telegram window will do.
	"""
	names: set[str] = set()
	for window in _telegramWindows():
		chatList = _findTelegramChatList(window)
		for row in _chatRowsWith(chatList, chatType) if chatList is not None else ():
			cells = _rowCells(_messageObject(row))
			if cells.get(_TYPE_CELL_AUTOMATION_ID) == chatType:
				names.add(cells.get(_NAME_CELL_AUTOMATION_ID, ""))
	return names - {""}


def _isSavedMessagesOpen(rows: Iterable[tuple[Any, str]]) -> bool | None:
	"""Return whether the open chat, which ends with these rows, is the one with oneself.

	Telegram does not mark the messages there as one's own. It titles the window
	"Saved Messages" in its own language, and the chat list gives the same words as
	the type of that chat, whose name is that of the user. A group can be named
	"Group" like the type of the others, but the list then has a chat of that name.
	A message from the user by name is needed too: in any other chat, Telegram calls
	the user "Me" and gives the message a read state. Returns None while there is no
	such message.
	"""
	# What follows the name of the chat is described in ``_chatTitle``.
	title = re.split(" \u2013| @ ", _chatTitle())[0]
	if not title:
		return False
	try:
		messages = [_rowCells(_messageObject(row)) for row, _name in rows]
		if any(_SEEN_CELL_AUTOMATION_ID in cells for cells in messages):
			return False
		senders = {cells.get(_SENDER_CELL_AUTOMATION_ID, "") for cells in messages}
		if senders & _learnedSavedMessages.get(title, set()):
			return True
		names = _namesOfChatsOfType(title)
	except Exception:
		log.debugWarning("Telegram's chat list could not be searched", exc_info=True)
		return False
	if not names or title in names:
		return False
	found = senders & names
	if not found:
		return None
	_learnedSavedMessages.setdefault(title, set()).update(found)
	return True


def _titleNames(title: str, name: str) -> bool:
	"""Return whether a window title is that of the chat with this name."""
	name = name.translate(_DIRECTION_MARKS).strip()
	return bool(name) and (title == name or title.startswith((f"{name} \u2013", f"{name} @ ")))


def _messageListOf(message: object) -> Any | None:
	try:
		walker = _uiaHandler().clientObject.RawViewWalker
		return _usableElement(walker.GetParentElement(_uiaElement(message)))
	except Exception:
		return None


def _spokenSender(message: object, cells: dict[str, str], sender: str) -> str:
	"""Return what to say for a message's sender, or "" for nothing."""
	global _groupMessageList
	names = _setting(SENDER_NAMES)
	# Telegram gives a read state only to one's own messages.
	if _SEEN_CELL_AUTOMATION_ID in cells:
		if names not in (SENDER_NAMES_ALL, SENDER_NAMES_SENT):
			return ""
		# Translators: The sender of the user's own Telegram messages.
		return _("You") if _setting(SAY_YOU) else sender
	if names in (SENDER_NAMES_ALL, SENDER_NAMES_RECEIVED):
		return sender
	messageList = _messageListOf(message)
	if not _titleNames(_chatTitle(), sender):
		# Someone else writes here, so this is a group.
		_groupMessageList = messageList
		return sender
	# The person or channel the chat is with, unless this is a group that has a
	# member of the same name. Members of a group are always named.
	return sender if _sameUIAElement(messageList, _groupMessageList) else ""


def _readMessageOpening(message: object, cells: dict[str, str], name: str) -> str:
	"""Read the read state and the sender, which open a message, as the settings say."""
	opening: list[str] = []
	seen = cells.get(_SEEN_CELL_AUTOMATION_ID)
	if seen and name.startswith(f"{seen}\n"):
		name = name[len(seen) + 1 :]
		if not (_setting(OMIT_SEEN) and _isSeenText(seen)):
			opening.append(seen)
	sender = cells.get(_SENDER_CELL_AUTOMATION_ID)
	if sender and name.startswith(f"{sender}\n"):
		name = name[len(sender) + 1 :]
		spoken = _spokenSender(message, cells, sender)
		if spoken:
			opening.append(spoken)
	return "\n".join((*opening, name))


def _readTextBeforeMedia(cells: dict[str, str], name: str) -> str:
	"""Move the text of a message with a file or photo before the media's own line."""
	text = cells.get(_TEXT_CELL_AUTOMATION_ID)
	if not text or not _setting(TEXT_BEFORE_MEDIA):
		return name
	media = ", ".join(
		cells[identifier]
		for identifier in _MEDIA_CELL_AUTOMATION_IDS
		if identifier in cells and not (identifier == "spoiler" and "download" in cells)
	)
	if not media:
		return name
	return f"\n{name}\n".replace(f"\n{media}\n{text}\n", f"\n{text}\n{media}\n", 1)[1:-1]


def _withoutChatStatus(cells: dict[str, str], lastMessage: str) -> str:
	"""Leave "Received" and "Seen" out of the part of a chat about its last message.

	Telegram puts the state of one's own message before the text, and "Received"
	after the text and its reactions. "Not seen", "Sending" and "Failed" stay.
	"""
	status = cells.get(_DELIVERY_CELL_AUTOMATION_ID)
	if not status:
		return lastMessage
	text = cells.get(_TEXT_CELL_AUTOMATION_ID, "")
	if text and lastMessage.startswith(f"{status}, {text}"):
		return lastMessage[len(status) + 2 :] if _isSeenText(status) else lastMessage
	sender = cells.get(_SENDER_CELL_AUTOMATION_ID)
	received = f"{sender}: {text}" if sender and text else text
	if not lastMessage.startswith(received):
		return lastMessage
	# Searched from the end, where only the time follows, so that a reaction or
	# the text itself is never cut.
	rest = f"{lastMessage[len(received) :]}, " if received else f", {lastMessage}, "
	position = rest.rfind(f", {status}, ")
	if position < 0:
		return lastMessage
	rest = rest[:position] + rest[position + len(status) + 2 :]
	return f"{received}{rest[:-2]}" if received else rest[2:-2]


def _readChat(obj: object, name: str) -> str:
	"""Read a row of the chat list as the settings say."""
	omitStatus = _setting(OMIT_CHAT_STATUS)
	typePosition = _setting(CHAT_TYPE_POSITION)
	sayMuted = _setting(SAY_MUTED_CHATS)
	if not omitStatus and typePosition == CHAT_TYPE_BEFORE_NAME and sayMuted:
		return name
	cells = _rowCells(obj)
	identifiers = [identifier for identifier in _CHAT_CELL_AUTOMATION_IDS if identifier in cells]
	chat = ", ".join(cells[identifier] for identifier in identifiers)
	# Topics and folders are worded differently, and are left as Telegram reads them.
	if _NAME_CELL_AUTOMATION_ID not in cells or not f"{name}, ".startswith(f"{chat}, "):
		return name
	lastMessage = name[len(chat) + 2 :]
	if _TYPE_CELL_AUTOMATION_ID in cells and typePosition != CHAT_TYPE_BEFORE_NAME:
		identifiers.remove(_TYPE_CELL_AUTOMATION_ID)
		if typePosition == CHAT_TYPE_AFTER_NAME:
			identifiers.insert(1, _TYPE_CELL_AUTOMATION_ID)
	if not sayMuted and _MUTED_CELL_AUTOMATION_ID in identifiers:
		identifiers.remove(_MUTED_CELL_AUTOMATION_ID)
	if omitStatus:
		lastMessage = _withoutChatStatus(cells, lastMessage)
	parts = [cells[identifier] for identifier in identifiers]
	if lastMessage:
		parts.append(lastMessage)
	return ", ".join(parts)


def _spokenRowName(obj: object, name: str) -> str:
	"""Read a message or a chat as the settings say, and anything else as it is."""
	if _isChatRow(obj):
		return _readChat(obj, name)
	if not _isMessageRow(obj):
		return name
	cells = _rowCells(obj)
	return _readTextBeforeMedia(cells, _readMessageOpening(obj, cells, _readReply(cells, name)))


class _WatchedMessages(NamedTuple):
	"""The end of the open chat, as it was when it was last looked at."""

	window: Any
	messageList: Any
	keys: tuple[str, ...]
	# Where the focus was when the window had no chat, and how often in a row the window
	# had no chat, or the chat no messages.
	focus: Any = None
	searches: int = 0
	# The user's own messages that Telegram has not sent yet.
	sending: tuple[Any, ...] = ()
	# Whether this is the chat with oneself, once a message has made it matter.
	isSavedMessages: bool | None = None


_watchedMessages: _WatchedMessages | None = None
_messageWatch: object | None = None


def _lastMessages(messageList: Any, limit: int) -> tuple[tuple[Any, str], ...]:
	"""Return up to limit messages from the end of a message list, in order, with their names.

	Raises when the list is gone. Each message takes one request to Telegram.
	"""
	if _elementLeft(messageList) is None:
		# Telegram shows something else in its place. A hidden widget has no size.
		raise LookupError("The message list is not shown")
	client: Any = _uiaHandler().clientObject
	walker = client.RawViewWalker
	request = client.CreateCacheRequest()
	request.AddProperty(UIAHandler.UIA_ControlTypePropertyId)
	request.AddProperty(UIAHandler.UIA_NamePropertyId)
	rows: list[tuple[Any, str]] = []
	element = _usableElement(walker.GetLastChildElementBuildCache(messageList, request))
	for _step in range(limit):
		if element is None:
			break
		if element.CachedControlType == UIAHandler.UIA_ListItemControlTypeId:
			rows.append((element, element.CachedName or ""))
		element = _usableElement(walker.GetPreviousSiblingElementBuildCache(element, request))
	return tuple(reversed(rows))


def _messageObject(row: Any) -> Any:
	"""Return the NVDA object of a row that ``_lastMessages`` found."""
	return UIA(UIAElement=row.buildUpdatedCache(_uiaHandler().baseCacheRequest))


def _messageKey(name: str) -> str:
	"""Return what tells a message from the others, without its read state, which changes."""
	state, _separator, rest = name.partition("\n")
	return rest if rest and (state in _NOT_SEEN_TEXTS or _isSeenText(state)) else name


def _isOwnMessage(message: Any, name: str) -> bool:
	# Telegram gives a read state, which comes first, only to one's own messages.
	state = name.partition("\n")[0]
	return state in _NOT_SEEN_TEXTS or _isSeenText(state) or _SEEN_CELL_AUTOMATION_ID in _rowCells(message)


def _isChangedMessage(cells: dict[str, str], old: tuple[str, ...]) -> bool:
	"""Return whether a message is one of these earlier ones, with a new state or more text."""
	if _EDITED_CELL_AUTOMATION_ID in cells:
		return True
	lasting = [cells[identifier] for identifier in _LASTING_CELL_AUTOMATION_IDS if identifier in cells]
	if _DOWNLOAD_CELL_AUTOMATION_ID in cells or _DIMENSIONS_CELL_AUTOMATION_ID in cells:
		lasting.append(cells.get("media_type", ""))
	text = cells.get(_TEXT_CELL_AUTOMATION_ID, "")
	return any(
		all(part in name for part in lasting)
		# A bot can write its answer bit by bit.
		and (text in name or any(line and text.startswith(line) for line in name.split("\n")[1:]))
		for name in old
	)


def _countNewMessages(
	old: tuple[str, ...],
	keys: tuple[str, ...],
	cellsOf: Callable[[int], dict[str, str]],
) -> int:
	"""Return how many messages have been added at the end of the chat.

	Telegram loads a long chat in parts, at either end, and messages can change or
	be deleted while others arrive. So the old end is looked for in the new one,
	and nothing is new when it is not there. A last part of a few messages cannot
	be told from messages that have just arrived. CellsOf gives the cells of the
	message at an index.
	"""
	changes = SequenceMatcher(None, old, keys, autojunk=False).get_opcodes()
	kept = next((positions for change, *positions in changes if change == "equal"), None)
	if kept is None:
		return 0
	# What comes before the first message that was kept has been loaded from the history.
	# After it, there are at least as many new messages as there are more of them now.
	growth = (len(keys) - kept[3]) - (len(old) - kept[1])
	if growth > _MAX_NEW_MESSAGES:
		return 0
	change, oldStart, oldEnd, start, end = changes[-1]
	# The messages here have changed, or have arrived, maybe as others were deleted.
	added = 0
	for index in reversed(range(start, end) if change == "replace" else ()):
		cells = cellsOf(index)
		if _TIME_CELL_AUTOMATION_ID not in cells:
			# A service message or an older Telegram, where this cannot be told.
			break
		if _isChangedMessage(cells, old[oldStart:oldEnd]):
			break
		added += 1
	if change == "insert":
		added = end - start
	added = max(added, growth)
	return added if added <= _MAX_NEW_MESSAGES else 0


def _ownDeliveryText(row: Any) -> str | None:
	"""Return what Telegram says of the delivery of a message of the user's own.

	It is "" when Telegram does not say, and None for any other row or one that is gone.
	"""
	try:
		cells = _rowCells(_messageObject(row))
	except Exception:
		return None
	return cells.get(_DELIVERY_CELL_AUTOMATION_ID, "") if _SEEN_CELL_AUTOMATION_ID in cells else None


def _playSentSound() -> None:
	try:
		import nvwave

		nvwave.playWaveFile(_SENT_SOUND_PATH)
	except Exception:
		log.debugWarning("The sound for a sent message could not be played", exc_info=True)


def _soundSentMessages(sending: tuple[Any, ...], added: list[Any], earlier: list[Any]) -> tuple[Any, ...]:
	"""Play a sound if one of the user's own messages has been sent since the last look.

	Takes the messages that were being sent, the user's own that are new, and the
	rows before the new ones. Returns the messages that are still being sent.

	Telegram has only words, in its own language, for "Sending", "Sent" and "Failed".
	"Sent" is learned from messages that have been read. Until there has been one,
	a new message counts as sent.
	"""
	texts = [(row, _ownDeliveryText(row)) for row in sending]
	# One that is gone has not been sent.
	texts = [(row, text) for row, text in texts if text is not None]
	texts += [(row, _ownDeliveryText(row) or "") for row in added]
	if any(text and text not in _learnedSentTexts for _row, text in texts[len(texts) - len(added) :]):
		# Reading the earlier messages learns the word from those that have been read.
		for row in earlier:
			_ownDeliveryText(row)
	waiting = tuple(row for row, text in texts if text and _learnedSentTexts and text not in _learnedSentTexts)
	if len(waiting) < len(texts):
		_playSentSound()
	return waiting


def _readNewMessages() -> None:
	"""Read the messages from others that have arrived in the open chat since the last look.

	The user's own are told by a sound once they have been sent.
	"""
	global _watchedMessages
	old = _watchedMessages
	window = _foregroundObject()
	searches = 0
	if old is not None and window == old.window and old.messageList is None:
		if _focusObject() == old.focus:
			if old.searches >= _CHAT_SEARCHES:
				# Nothing has been opened since, so the whole window is not searched again.
				return
			searches = old.searches
		old = None
	# Forgotten until this look has succeeded, so that a list that is gone is looked for again.
	_watchedMessages = None
	if old is None or window != old.window:
		# Each window has a chat of its own, and that of a call has none.
		old = None
		messageList = _findMessageList()
		if messageList is None:
			_watchedMessages = _WatchedMessages(window, None, (), _focusObject(), searches + 1)
			return
	else:
		messageList = old.messageList
	rows = _lastMessages(messageList, _WATCHED_MESSAGES)
	names = tuple(name for _row, name in rows)
	keys = tuple(map(_messageKey, names))
	if not keys:
		searches = old.searches if old is not None else 0
		_watchedMessages = _WatchedMessages(window, messageList, (), searches=searches + 1)
		return
	_watchedMessages = _WatchedMessages(window, messageList, keys)
	if old is None:
		return
	if old.keys:
		added = _countNewMessages(old.keys, keys, lambda index: _rowCells(_messageObject(rows[index][0])))
	else:
		# A chat that was empty for a while was not loading, so its first messages are new.
		isNew = old.searches >= _CHAT_SEARCHES and len(keys) <= _MAX_NEW_MESSAGES
		added = len(keys) if isNew else 0
	own: list[Any] = []
	isSavedMessages = old.isSavedMessages
	for row, name in rows[len(rows) - added :]:
		if not name:
			continue
		message = _messageObject(row)
		isOwn = _isOwnMessage(message, name)
		if not isOwn:
			if isSavedMessages is None:
				isSavedMessages = _isSavedMessagesOpen(rows)
			isOwn = bool(isSavedMessages)
		if isOwn:
			own.append(row)
		elif _setting(READ_NEW_MESSAGES):
			ui.message(_spokenRowName(message, name))
	_watchedMessages = _watchedMessages._replace(isSavedMessages=isSavedMessages)
	if _setting(PLAY_SENT_SOUND):
		earlier = [row for row, _name in rows[: len(rows) - added]]
		sending = _soundSentMessages(old.sending, own, earlier)
		_watchedMessages = _watchedMessages._replace(sending=sending)


def watchMessages(isTelegramInForeground: Callable[[], bool]) -> None:
	"""Tell of new messages in the open chat from now on, while Telegram is in the foreground.

	Telegram sends no event when a message arrives, so the end of the chat is
	looked at regularly. Behind another window Telegram shows notifications.
	"""
	global _messageWatch
	watch = _messageWatch = object()

	def look() -> None:
		global _watchedMessages
		if _messageWatch is not watch:
			return
		try:
			isWanted = _setting(READ_NEW_MESSAGES) or _setting(PLAY_SENT_SOUND)
			if isWanted and isTelegramInForeground():
				_readNewMessages()
			else:
				_watchedMessages = None
		except Exception:
			_watchedMessages = None
			log.debugWarning("Telegram's new messages could not be read", exc_info=True)
		core.callLater(_MESSAGE_WATCH_MS, look)

	core.callLater(_MESSAGE_WATCH_MS, look)


def stopWatchingMessages() -> None:
	global _messageWatch, _watchedMessages
	_messageWatch = _watchedMessages = None


def omitsListName(obj: object) -> bool:
	"""Return whether focus entering this object should pass without its name."""
	return bool(_setting(OMIT_LIST_NAMES)) and _isNamedList(obj)


def isOnMessage() -> bool:
	"""Return whether the commands for a message have one to act on.

	Everywhere else, Left Arrow, Enter and Backspace belong to the caret, a
	selection or a control, and NVDA's own handling of them must stay in place.
	"""
	focus = _focusObject()
	return focus is not None and _isMessageRow(focus)


def reportReplyQuote() -> bool:
	"""Read who the focused reply answers and the original message, like UnigramPlus.

	Returns False when focus is not on a message, so the caller can pass Left
	Arrow on to Telegram.
	"""
	if not isOnMessage():
		return False
	cells = _rowCells(_focusObject())
	reply = cells.get(_REPLY_CELL_AUTOMATION_ID) or cells.get("quote")
	if not reply:
		# Translators: Reported when Left Arrow is pressed on a Telegram message that does not reply to another.
		ui.message(_("Not a reply"))
		return True
	for pattern in _REPLY_WORDING_PATTERNS:
		match = pattern.fullmatch(reply)
		if match is not None:
			reply = f"{match['name']}: {match['text']}"
			break
	ui.message(reply.strip())
	return True


def _stripTrailingUrlPunctuation(value: str) -> str:
	"""Remove sentence punctuation without damaging balanced URL brackets."""
	value = value.rstrip(_URL_TRAILING_PUNCTUATION)
	for opening, closing in (("(", ")"), ("[", "]"), ("{", "}")):
		while value.endswith(closing) and value.count(closing) > value.count(opening):
			value = value[:-1]
	return value


def _linkDedupKey(url: str) -> str:
	"""Fold only the scheme and host, which are the case-insensitive parts.

	Paths and query values are case-sensitive, so folding a whole URL would hide
	``/User`` behind ``/user`` and drop a link the message really contains.
	"""
	parts = _URL_PARTS.match(url)
	if parts is None:
		return url
	return "".join(
		(parts["scheme"].casefold(), parts["slashes"] or "", parts["authority"].casefold(), parts["rest"]),
	)


def _linkFromMatch(match: re.Match[str]) -> str:
	value = _stripTrailingUrlPunctuation(match.group(0))
	if not value:
		return ""
	if match["uri"]:
		return value
	if match["www"]:
		return f"https://{value}"
	if match["email"]:
		return f"mailto:{value}"
	if match["domain"] and (match["domainRest"] or (match["tld"] or "").casefold() in _COMMON_TLDS):
		return f"https://{value}"
	return ""


def linksFromMessageText(text: str) -> tuple[str, ...]:
	"""Extract the unique web, mail and Telegram links in a message, in order."""
	links: list[str] = []
	seen: set[str] = set()
	for match in _MESSAGE_LINK_PATTERN.finditer(text):
		link = _linkFromMatch(match)
		key = _linkDedupKey(link)
		if link and key not in seen:
			seen.add(key)
			links.append(link)
	return tuple(links)


def _redactedLink(url: str) -> str:
	"""Describe a link for the log without the secrets it may carry.

	Password resets, signed downloads and OAuth callbacks keep credentials in
	the path, query and fragment, and a URL can carry a user name and password
	before its host. NVDA logs are shared to get help, so only the scheme and
	host are recorded; ``mailto:`` is reduced to the scheme alone.
	"""
	parts = _URL_PARTS.match(url)
	if parts is None:
		return "<link>"
	if not parts["slashes"]:
		return parts["scheme"]
	return f"{parts['scheme']}{parts['slashes']}{parts['authority'].rpartition('@')[2]}"


def _startFile(url: str) -> None:
	os.startfile(url)


def _openMessageLink(url: str) -> None:
	"""Open a link through the handler the system has for it."""
	if not url.casefold().startswith(_OPENABLE_SCHEMES):
		# linksFromMessageText only produces these schemes; refuse anything else.
		ui.message(_("Unable to open link"))
		return
	log.debug("Telegram opening message link for %s", _redactedLink(url))
	try:
		_startFile(url)
	except Exception:
		ui.message(_("Unable to open link"))


def _showMessageLinksMenu(links: tuple[str, ...]) -> None:
	"""Show a non-blocking NVDA-owned chooser listing the message's links."""
	global _messageLinksDialog
	try:
		import gui
		import wx

		if _messageLinksDialog is not None:
			_messageLinksDialog.Destroy()
			_messageLinksDialog = None

		gui.mainFrame.prePopup()
		try:
			dialog = wx.SingleChoiceDialog(
				gui.mainFrame,
				# Translators: The prompt of the dialog listing the links in a Telegram message.
				_("Select a link to open"),
				# Translators: The title of the dialog listing the links in a Telegram message.
				_("Links in message"),
				list(links),
			)
			_messageLinksDialog = dialog
			dialog.SetSelection(0)
			selectedIndex = 0

			def onSelect(event: object) -> None:
				nonlocal selectedIndex
				selection = cast(Any, event).GetSelection()
				if 0 <= selection < len(links):
					selectedIndex = selection

			def onOpen(event: object) -> None:
				link = links[selectedIndex]
				dialog.Close()
				wx.CallAfter(_openMessageLink, link)

			def onClose(event: object) -> None:
				global _messageLinksDialog
				if _messageLinksDialog is dialog:
					_messageLinksDialog = None
				# Closing a modeless dialog only hides it; destroy it so each
				# closed chooser does not keep its native window alive.
				dialog.Destroy()

			dialog.Bind(wx.EVT_LISTBOX, onSelect)
			dialog.Bind(wx.EVT_BUTTON, onOpen, id=wx.ID_OK)
			dialog.Bind(wx.EVT_CLOSE, onClose)
			dialog.Show()
			dialog.Raise()
		finally:
			gui.mainFrame.postPopup()
	except Exception:
		log.exception("Telegram link chooser failed to open")
		# Translators: Reported when the list of links in a Telegram message cannot be shown.
		ui.message(_("Unable to show links"))


def showMessageLinks() -> bool:
	"""Open or list the links in the focused message.

	Returns False when focus is not on a message, so the caller can pass
	Ctrl+Enter on to Telegram (it sends a message from the composer).
	"""
	focus = _focusObject()
	if focus is None or not isTelegramMessage(focus):
		return False
	element = _uiaElement(focus)
	text = _currentName(element) if element is not None else ""
	if not text:
		text = _safeStringAttribute(focus, "name")
	links = linksFromMessageText(text)
	log.debug("Telegram message holds %d link(s)", len(links))
	if not links:
		# Translators: Reported when the focused Telegram message has no links.
		ui.message(_("No links in this message"))
	elif len(links) == 1:
		_openMessageLink(links[0])
	else:
		_showMessageLinksMenu(links)
	return True


def _hasScreenReaderBar(window: Any) -> bool | None:
	"""Return whether a main window shows the bar, or None if it has no body.

	Unlike the shared query helpers, this lets a failed query raise, because the
	caller must not mistake it for a search that found nothing.
	"""
	client: Any = _uiaHandler().clientObject
	bodyCondition = _rttiClassCondition(client, _MAIN_WINDOW_BODY_CLASS_NAME)
	barCondition = _rttiClassCondition(client, _WINDOW_BAR_CLASS_NAME)
	buttonCondition = _propertyCondition(
		client,
		UIAHandler.UIA_ControlTypePropertyId,
		UIAHandler.UIA_ButtonControlTypeId,
	)

	def findAll(element: Any, scope: int, condition: Any) -> list[Any]:
		found = element.FindAll(scope, condition)
		# A NULL array is how a provider may say that there is no match.
		return [found.GetElement(index) for index in range(found.Length)] if found else []

	bodies = findAll(window, UIAHandler.TreeScope_Children, bodyCondition)
	if not bodies:
		return None
	# Telegram's warning about an outdated system is a bar of the same class,
	# but only that one has a button that UIA can see.
	return any(
		not findAll(bar, UIAHandler.TreeScope_Subtree, buttonCondition)
		for body in bodies
		for bar in findAll(body, UIAHandler.TreeScope_Children, barCondition)
	)


def screenReaderModeActive() -> bool | None:
	"""Return whether Telegram works in its screen reader mode, or None if unreadable.

	Telegram has no property for the mode, but shows a bar in every main window
	for exactly as long as the mode is active. The bar has no accessible name, so
	it is found by its class. Qt leaves hidden widgets out of the UIA tree, so a
	readable window without the bar means that the mode is off.
	"""
	for window in _telegramWindows():
		element = _uiaElement(window)
		if element is None or _rawNormalizedClassName(element) != _MAIN_WINDOW_CLASS_NAME:
			continue
		try:
			active = _hasScreenReaderBar(element)
		except Exception:
			log.debugWarning("Telegram's screen reader bar could not be looked up", exc_info=True)
			continue
		if active is not None:
			return active
	return None


def _telegramVersion() -> str:
	try:
		return str(_foregroundObject().appModule.productVersion or "").strip()
	except Exception:
		return ""


def _showTextWindow(title: str, text: str) -> None:
	"""Show text in a read-only window that Escape closes."""
	global _versionsWindow
	import gui
	import wx

	if _versionsWindow is not None:
		_versionsWindow.Destroy()
		_versionsWindow = None

	gui.mainFrame.prePopup()
	try:
		window = wx.Frame(gui.mainFrame, title=title)
		_versionsWindow = window
		sizer = wx.BoxSizer(wx.VERTICAL)
		output = wx.TextCtrl(window, style=wx.TE_MULTILINE | wx.TE_READONLY | wx.TE_RICH)
		sizer.Add(output, proportion=1, flag=wx.EXPAND)
		window.SetSizer(sizer)

		def onKeyDown(event: object) -> None:
			if cast(Any, event).GetKeyCode() == wx.WXK_ESCAPE:
				window.Close()
			else:
				cast(Any, event).Skip()

		def onClose(event: object) -> None:
			global _versionsWindow
			if _versionsWindow is window:
				_versionsWindow = None
			window.Destroy()

		output.Bind(wx.EVT_KEY_DOWN, onKeyDown)
		window.Bind(wx.EVT_CLOSE, onClose)
		output.SetValue(text)
		output.SetInsertionPoint(0)
		window.Maximize()
		window.Show()
		window.Raise()
		output.SetFocus()
	finally:
		gui.mainFrame.postPopup()


def showVersions(addonName: str, addonVersion: str) -> None:
	"""Show the versions of Telegram and this add-on, and Telegram's screen reader mode."""
	active = screenReaderModeActive()
	if active is None:
		# Translators: The state of Telegram's screen reader mode when it cannot be determined.
		mode = _("unknown")
	elif active:
		# Translators: The state of Telegram's screen reader mode.
		mode = _("enabled")
	else:
		# Translators: The state of Telegram's screen reader mode.
		mode = _("disabled")
	# Translators: Shown by the command for version information. Keep the text in
	# braces unchanged; it is replaced with each version and with the mode's state.
	text = _(
		"Telegram Desktop version: {telegramVersion}.\n"
		"Add-on version: {addonVersion}.\n"
		"Telegram's screen reader mode: {screenReaderMode}."
	).format(
		telegramVersion=_telegramVersion() or "-",
		addonVersion=addonVersion or "-",
		screenReaderMode=mode,
	)
	try:
		_showTextWindow(addonName, text)
	except Exception:
		log.exception("Telegram version window failed to open")
		ui.message(text)


if not _hasUIA:
	from ._telegramAtSpi import (  # noqa: F811 # pyright: ignore[reportPrivateUsage]
		_automationId,
		_cellTexts,
		_chatRowsWith,
		_currentName,
		_elementLeft,
		_elementName,
		_findChatFolders,
		_findChatListItem,
		_findMessageInput,
		_findMessageList,
		_findPlayerCloseButton,
		_findSpeedButton,
		_findTelegramChatList,
		_findTelegramMainMenuButton,
		_findTelegramMainMenuButtonFromPoints,
		_foregroundProcessID,
		_hasDeviceSelectionCorner,
		_isChatRow,
		_isDeviceSelectionCorner,
		_hasLeftButton,
		_isInForegroundWindow,
		_isMessageRow,
		_isNamedList,
		_isSelected,
		_lastMessages,
		_messageListOf,
		_messageObject,
		_openMenuItems,
		_press,
		_pressTakesFocus,
		_providerName,
		_sameUIAElement,
		_selectedChild,
		_setElementFocus,
		_startFile,
		_telegramMainWindow,
		_telegramVersion,
		_uiaElement,
		_visibleCallButtons,
		_windowTitle,
		isTelegramMessage,
		screenReaderModeActive,
	)
