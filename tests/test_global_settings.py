import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PyQt6.QtWidgets import QApplication, QCheckBox

from konfigurator.models import ConfigFile, GlobalSettings, TtsVoice
from konfigurator.ui.global_settings import GlobalSettingsWidget


def test_global_accessibility_settings_round_trip():
    app = QApplication.instance() or QApplication([])
    settings = GlobalSettings(
        themeMode="light",
        screenReaderMode="on",
        ttsEnabled=False,
        speechRate=0.8,
        speechVolume=0.4,
        ttsEngine="example.engine",
        ttsVoice=TtsVoice(name="Hlas", locale="cs-CZ"),
        resultDisplayMode="text",
        announceFractionAvailability=False,
    )

    widget = GlobalSettingsWidget(settings)
    collected = widget.collect()

    assert collected.themeMode == "light"
    assert collected.screenReaderMode == "on"
    assert collected.ttsEnabled is False
    assert collected.speechRate == 0.8
    assert collected.speechVolume == 0.4
    assert collected.ttsEngine == "example.engine"
    assert collected.ttsVoice == TtsVoice(name="Hlas", locale="cs-CZ")
    assert collected.resultDisplayMode == "text"
    assert collected.announceFractionAvailability is False
    widget.close()
    app.processEvents()


def test_announce_fraction_off_survives_export_and_reload():
    app = QApplication.instance() or QApplication([])
    cfg = ConfigFile(globalSettings=GlobalSettings(announceFractionAvailability=False))
    reloaded = ConfigFile.from_dict(cfg.to_dict())
    assert reloaded.globalSettings.announceFractionAvailability is False


def test_only_one_announce_fraction_checkbox():
    app = QApplication.instance() or QApplication([])
    widget = GlobalSettingsWidget(GlobalSettings())
    matches = [c for c in widget.findChildren(QCheckBox) if c.accessibleName() == "Oznamovat dostupný zlomek"]
    assert len(matches) == 1
    widget.close()
    app.processEvents()


def test_speech_output_widgets_uniform_min_height():
    app = QApplication.instance() or QApplication([])
    widget = GlobalSettingsWidget(GlobalSettings())
    heights = {
        widget.speechRateSpin.minimumHeight(),
        widget.speechVolumeSpin.minimumHeight(),
        widget.ttsEngineEdit.minimumHeight(),
        widget.ttsVoiceNameEdit.minimumHeight(),
        widget.ttsVoiceLocaleCombo.minimumHeight(),
        widget.resultDisplayModeCombo.minimumHeight(),
    }
    assert len(heights) == 1
    widget.close()
    app.processEvents()


def test_speech_output_accessible_names_preserved():
    app = QApplication.instance() or QApplication([])
    widget = GlobalSettingsWidget(GlobalSettings())
    assert widget.speechRateSpin.accessibleName() == "Rychlost řeči"
    assert widget.speechVolumeSpin.accessibleName() == "Hlasitost řeči"
    assert widget.ttsEngineEdit.accessibleName() == "TTS engine"
    assert widget.ttsVoiceNameEdit.accessibleName() == "Název hlasu"
    assert widget.ttsVoiceLocaleCombo.accessibleName() == "Jazyk hlasu"
    assert widget.resultDisplayModeCombo.accessibleName() == "Způsob zobrazení výsledku"
    widget.close()
    app.processEvents()
