# Plán: Oprava výšky polí hlasového výstupu + ověření oznamování zlomku

## 1. Aktuální stav oznamování zlomku (ověřeno v kódu)

Funkce je **již plně implementována a konzistentní napříč vrstvami**:

- Datový model: `GlobalSettings.announceFractionAvailability: bool = True` — `models.py:261`.
- JSON kontrakt v3: povinné pole + typ boolean — `assets/config_schema_v3.json:172` a `:233`.
- Validátor: pole je v seznamu globálních nastavení v3 — `validator.py:142`.
- UI: jediné zaškrtávací políčko `announceFractionCheck` — `ui/global_settings.py:109-110`, vložené jednou do formuláře `:119`.
- Načtení: `_load()` → `setChecked(gs.announceFractionAvailability)` — `:229`.
- Ukládání: `collect()` → `announceFractionAvailability=self.announceFractionCheck.isChecked()` — `:268`.
- Round-trip v modelu: `to_dict`/`from_dict` — `models.py:287` a `:325`.
- Test: `tests/test_global_settings.py` ověřuje `collect()` s hodnotou `False`.

**Závěr:** Nic se neduplikuje, datový model, JSON kontrakt ani verze schématu se nemění. Jediné, co chybí, je test pokrývající **export + opětovné načtení** (zatím je jen `collect()`), a test na **jedinost políčka**.

## 2. Příčina rozdílné výšky polí

Skupina „Čtečka a hlasový výstup“ používá `QFormLayout` (`ui/global_settings.py:78`) a vkládá do něj různé typy widgetů:

- `QDoubleSpinBox` (`speechRateSpin`, `speechVolumeSpin`)
- `QLineEdit` (`ttsEngineEdit`, `ttsVoiceNameEdit`)
- `QComboBox` / editovatelný `QComboBox` (`ttsVoiceLocaleCombo`, `resultDisplayModeCombo`)

Každá třída widgetu si **samostatně** počítá `sizeHint`/`minimumSizeHint` z aktuálního `QStyle` (jiné okraje rámečku, jiná výška s ohledem na šipku u comba). Aplikace nikde **neaplikuje jednotnou minimální výšku** (grep potvrdil, že v `src/` neexistuje žádné `setMinimumHeight`/`setFixedHeight`). Proto mají řádky formuláře nestejnou výšku a na Windows s nestandardním fontem/DPI jsou rozdíly viditelné.

## 3. Soubory, které bude nutné upravit

1. `src/konfigurator/ui/global_settings.py` — přidat pomocnou metodu pro jednotnou minimální výšku a aplikovat ji na 6 polí hlasového výstupu.
2. `tests/test_global_settings.py` — doplnit 4 testy (round-trip export/načtení, jediné políčko, jednotná výška, zachované accessible names).

Žádné změny v `models.py`, schématu, validátoru ani `io.py`.

## 4. Konkrétní návrh opravy výšky

V `GlobalSettingsWidget` přidat privátní metodu (např. `_apply_uniform_min_height`), která:

1. Spočítá cílovou výšku z metrik fontu a stylu (škáluje s DPI i systémovým písmem):
   - `fm = self.fontMetrics()`
   - `pad = self.style().pixelMetric(QStyle.PixelMetric.PM_ComboBoxFrameWidth)` (nebo ekvivalentní svislý okraj)
   - `height = fm.height() + 2 * pad + malá konstanta (např. 4)`
2. Pro každý z 6 widgetů zavolá `w.setMinimumHeight(height)`.

 Použití `setMinimumHeight` (ne `setFixedHeight`) zachová schopnost widgetu vyrůst při změně velikosti okna / většího DPI a neblokuje standardní vykreslení Qt.

Dotčené widgety: `speechRateSpin`, `speechVolumeSpin`, `ttsEngineEdit`, `ttsVoiceNameEdit`, `ttsVoiceLocaleCombo`, `resultDisplayModeCombo`.

Metodu volat na konci `_build_ui()` (po `addRow`), aby se výška aplikovala na hotové widgety. **Neměnit** vzhled ostatních skupin ani velikost checkboxů.

Import doplnit: `QStyle` z `PyQt6.QtWidgets`.

## 5. Návrh testů (do `tests/test_global_settings.py`)

1. `test_announce_fraction_off_survives_export_and_reload` — sestavit `ConfigFile` s `announceFractionAvailability=False`, projít `to_dict()` → `ConfigFile.from_dict()` (příp. `save_config`/`load_config` do temp souboru) a ověřit, že hodnota zůstane `False`.
2. `test_only_one_announce_fraction_checkbox` — `widget.findChildren(QCheckBox)` filtrované dle `accessibleName() == "Oznamovat dostupný zlomek"`; očekáváno přesně 1.
3. `test_speech_output_widgets_uniform_min_height` — pro 6 widgetů ověřit shodné `minimumHeight()`.
4. `test_speech_output_accessible_names_preserved` — ověřit `accessibleName()` všech 6 polí proti očekávaným českým názvům.

Testy jedou pod `QT_QPA_PLATFORM=offscreen` (existující konvence), `qt_api = "pyqt6"` je v `pyproject.toml`.

## 6. Rizika pro přístupnost a kompatibilitu

- **A11y:** Zachovány všechny `accessibleName`, pořadí fokusu (Tab) i standardní Qt widgety; žádné vlastní vykreslování. `setMinimumHeight` nemění sémantiku pro NVDA.
- **Kompatibilita:** Nemění se datový model, JSON schéma v3, validátor ani formát souboru; zpětná kompatibilita konfigurací zachována.
- **DPI/font:** Výška se odvozuje z `fontMetrics` + `style` pixelMetric, takže reaguje na DPI scaling i systémové písmo; `setMinimumHeight` umožňuje růst při resize.
- **Rozsah:** Flutter kalkulačka ani jiné repozitáře se nemění.

## Pořadí implementace (po schválení)

1. `global_settings.py`: import `QStyle`, nová metoda `_apply_uniform_min_height`, volání na konci `_build_ui()`.
2. `tests/test_global_settings.py`: 4 nové testy.
3. Spustit `pytest tests/test_global_settings.py`, poté celou sadu `pytest`.