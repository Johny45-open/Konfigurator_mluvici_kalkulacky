import json
import os
import pathlib
import tempfile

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


def test_show_intermediate_steps_default_is_false():
    assert GlobalSettings().showIntermediateStepsAutomatically is False
    assert GlobalSettings().to_dict()["showIntermediateStepsAutomatically"] is False


def test_show_intermediate_steps_true_and_false_survive_export_and_reload():
    for value in (True, False):
        cfg = ConfigFile(globalSettings=GlobalSettings(showIntermediateStepsAutomatically=value))
        exported = cfg.to_dict()
        assert exported["globalSettings"]["showIntermediateStepsAutomatically"] is value
        assert json.loads(json.dumps(exported))["globalSettings"]["showIntermediateStepsAutomatically"] is value
        reloaded = ConfigFile.from_dict(exported)
        assert reloaded.globalSettings.showIntermediateStepsAutomatically is value


def test_show_intermediate_steps_missing_in_dict_defaults_to_false():
    data = GlobalSettings(showIntermediateStepsAutomatically=True).to_dict()
    del data["showIntermediateStepsAutomatically"]
    assert GlobalSettings.from_dict(data).showIntermediateStepsAutomatically is False


def test_show_intermediate_steps_checkbox_loads_and_collects():
    app = QApplication.instance() or QApplication([])
    for value in (True, False):
        widget = GlobalSettingsWidget(GlobalSettings(showIntermediateStepsAutomatically=value))
        assert widget.showIntermediateStepsCheck.isChecked() == value
        assert widget.collect().showIntermediateStepsAutomatically is value
        widget.showIntermediateStepsCheck.setChecked(not value)
        assert widget.collect().showIntermediateStepsAutomatically is (not value)
        reopened = GlobalSettingsWidget(widget.collect())
        assert reopened.showIntermediateStepsCheck.isChecked() == (not value)
        reopened.close()
        widget.close()
        app.processEvents()


def test_show_intermediate_steps_checkbox_accessible_name():
    app = QApplication.instance() or QApplication([])
    widget = GlobalSettingsWidget(GlobalSettings())
    assert widget.showIntermediateStepsCheck.text() == "Automatické mezivýsledky"
    assert widget.showIntermediateStepsCheck.accessibleName() == "Automatické mezivýsledky"
    assert widget.showIntermediateStepsCheck.isChecked() is False
    matches = [c for c in widget.findChildren(QCheckBox) if c.accessibleName() == "Automatické mezivýsledky"]
    assert len(matches) == 1
    widget.close()
    app.processEvents()


def test_load_worker_migrates_legacy_v3_without_show_intermediate_steps():
    from konfigurator.models import AccessibilityProfile, AccessibilitySettings
    from konfigurator.workers import LoadWorker

    app = QApplication.instance() or QApplication([])
    raw = ConfigFile(
        profiles=[
            AccessibilityProfile(
                id="standard",
                name="Standard",
                isBuiltIn=True,
                settings=AccessibilitySettings(),
            )
        ]
    ).to_dict(include_metadata=True)
    del raw["globalSettings"]["showIntermediateStepsAutomatically"]
    with tempfile.TemporaryDirectory() as d:
        path = pathlib.Path(d) / "legacy_v3.json"
        path.write_text(json.dumps(raw), encoding="utf-8")
        loaded = []
        errors = []
        worker = LoadWorker(str(path))
        worker.finished_ok.connect(lambda cfg, vr: loaded.append(cfg))
        worker.finished_warn.connect(lambda cfg, vr: loaded.append(cfg))
        worker.error.connect(errors.append)
        worker.run()
        app.processEvents()
        assert errors == []
        assert len(loaded) == 1
        assert loaded[0].globalSettings.showIntermediateStepsAutomatically is False
