# Build customizations.

from site_scons.site_tools.NVDATool.typings import AddonInfo, BrailleTables, SymbolDictionaries
from site_scons.site_tools.NVDATool.utils import _


addon_info = AddonInfo(
	addon_name="telegramDesktop",
	addon_summary=_("Telegram Desktop Accessibility"),
	addon_description=_(
		"""Improves Telegram Desktop accessibility for NVDA users.

Adds Alt+1 to move focus to the chat list, Alt+M to open Telegram's main menu, Alt+N to decline a call or hang up, and NVDA+Alt+C to control notifications, proxies, themes and chat folders through Telegram's official command line interface. The add-on uses Telegram's stable UIA class information and leaves Telegram's native accessible names unchanged. Needs Telegram Desktop 7.6 or later."""
	),
	addon_version="0.1.6",
	addon_changelog=_(
		"""Telegram Desktop 7.6 or later is now needed. Added NVDA+Alt+C to control Telegram through its new official command line interface: notifications, connection, proxies, themes, chat folders and updates, with a guide to the permission that Telegram asks for the first time. Removed Alt+Y, Alt+A and Alt+V, because Telegram now has its own shortcuts in the call window: Enter answers, Ctrl+Shift+I mutes or unmutes the microphone, and Ctrl+Shift+O turns the camera on or off. Alt+N still hangs up. Added Ctrl+S to save the files and photos in a message, and Space to download a file or show it in its folder. New messages in the open chat are read as they arrive, and a sound tells when your own has been sent; both can be turned off in the settings. The media details of a message are now read before its text by default. Added support for Linux with Linda, a port of NVDA, where files can be shown but not downloaded with Space."""
	),
	addon_author="Ken Chang <lindsay714322@gmail.com>",
	addon_url=None,
	addon_sourceURL=None,
	addon_docFileName="readme.html",
	addon_minimumNVDAVersion="2024.1.0",
	addon_lastTestedNVDAVersion="2026.3.0",
	addon_updateChannel=None,
	addon_license="GNU General Public License version 2",
	addon_licenseURL=None,
)

pythonSources: list[str] = [
	"addon/appModules/*.py",
	"addon/globalPlugins/*.py",
]
i18nSources: list[str] = pythonSources + ["buildVars.py"]
excludedFiles: list[str] = [
	"**/__pycache__/*",
	"**/*.pyc",
	"**/*.pyo",
]
baseLanguage: str = "en"
markdownExtensions: list[str] = ["tables"]
brailleTables: BrailleTables = {}
symbolDictionaries: SymbolDictionaries = {}
