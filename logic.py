import csv
from pathlib import Path

from PyQt6 import QtCore, QtWidgets
from PyQt6.QtGui import QPixmap

from gui import Ui_MainWindow


def channels_csv_path() -> Path:
    """channels.csv path"""
    return Path(__file__).parent / "channels.csv"


def load_channels() -> list[dict]:
    """Load channels from CSV"""
    path = channels_csv_path()
    if not path.exists():
        raise FileNotFoundError("channels.csv not found")

    channels: list[dict] = []
    with open(path, "r", newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            if not row:
                continue
            if "id" not in row:
                continue

            try:
                channel_id = int(str(row.get("id", "")).strip())
            except ValueError:
                continue

            name = str(row.get("name", "")).strip()
            image = str(row.get("image", "")).strip()

            channels.append({"id": channel_id, "name": name, "image": image})

    if not channels:
        raise ValueError("channels.csv has no valid data")
    return channels


class TV:
    """TV model"""

    def __init__(self, channels: list[dict]) -> None:
        """Init TV"""
        if not channels:
            raise ValueError("No channels")
        self._channels = channels
        self._index = 0
        self.power_on = False
        self.muted = False
        self.volume = 0

    def toggle_power(self) -> None:
        """Power on/off"""
        self.power_on = not self.power_on
        if not self.power_on:
            self.muted = False
            self.volume = 0
        else:
            self.volume = 0

    def toggle_mute(self) -> None:
        """Mute on/off"""
        if self.power_on:
            self.muted = not self.muted

    def volume_up(self) -> None:
        """Volume +5"""
        self._set_volume(self.volume + 5)

    def volume_down(self) -> None:
        """Volume -5"""
        self._set_volume(self.volume - 5)

    def _set_volume(self, value: int) -> None:
        """Volume 0 till 100"""
        if not self.power_on:
            return
        if value < 0:
            value = 0
        if value > 100:
            value = 100
        self.volume = value

    def channel_up(self) -> None:
        """Next channel"""
        if self.power_on:
            self._index = (self._index + 1) % len(self._channels)

    def channel_down(self) -> None:
        """Prev channel"""
        if self.power_on:
            self._index = (self._index - 1) % len(self._channels)

    def go_to_id(self, channel_id: int) -> bool:
        """Go to id"""
        if not self.power_on:
            return False
        for i, ch in enumerate(self._channels):
            if ch["id"] == channel_id:
                self._index = i
                return True
        return False

    def current_channel(self) -> dict:
        """Current channel"""
        return self._channels[self._index]


class Television(QtWidgets.QMainWindow, Ui_MainWindow):
    """Main window"""

    def __init__(self) -> None:
        """Init UI"""
        super().__init__()
        self.setupUi(self)

        self._base_dir = Path(__file__).parent
        self._tv = TV(load_channels())


        self.powerButton.clicked.connect(lambda: self._safe(self._on_power))
        self.muteButton.clicked.connect(lambda: self._safe(self._on_mute))
        self.volUpButton.clicked.connect(lambda: self._safe(self._on_vol_up))
        self.volDownButton.clicked.connect(lambda: self._safe(self._on_vol_down))
        self.chUpButton.clicked.connect(lambda: self._safe(self._on_ch_up))
        self.chDownButton.clicked.connect(lambda: self._safe(self._on_ch_down))
        self.goButton.clicked.connect(lambda: self._safe(self._on_go))

        self._refresh()

    def _safe(self, func) -> None:
        """Run action safe"""
        try:
            func()
        except Exception as e:
            QtWidgets.QMessageBox.critical(self, "Error", str(e))

    def _set_status(self, text: str, ok: bool) -> None:
        """Status text"""
        self.statusLabel.setText(text)
        self.statusLabel.setStyleSheet("color: green;" if ok else "color: red;")

    def _on_power(self) -> None:
        """Power click"""
        self._tv.toggle_power()
        self._set_status("", True)
        self._refresh()

    def _on_mute(self) -> None:
        """Mute click"""
        self._tv.toggle_mute()
        self._refresh()

    def _on_vol_up(self) -> None:
        """Vol up click"""
        self._tv.volume_up()
        self._refresh()

    def _on_vol_down(self) -> None:
        """Vol down click"""
        self._tv.volume_down()
        self._refresh()

    def _on_ch_up(self) -> None:
        """Ch up click"""
        self._tv.channel_up()
        self._refresh()

    def _on_ch_down(self) -> None:
        """Ch down click"""
        self._tv.channel_down()
        self._refresh()

    def _on_go(self) -> None:
        """Go click"""
        text = self.channelIdEdit.text().strip()

        if text == "":
            self._set_status("Enter channel id", False)
            return

        if not text.isdigit():
            self._set_status("Type only channel number", False)
            self.channelIdEdit.clear()
            return

        channel_id = int(text)

        if not self._tv.power_on:
            self._set_status("Turn TV on first", False)
            return

        ok = self._tv.go_to_id(channel_id)

        if ok:
            self._refresh()
            self._set_status("Channel changed", True)
            self.channelIdEdit.clear()
        else:
            self._refresh()
            self._set_status("3 channels are available, type 1, 2 or 3", False)
            self.channelIdEdit.clear()

    def _refresh(self) -> None:
        """UI refresh"""
        on = self._tv.power_on

        for w in (
            self.muteButton,
            self.volUpButton,
            self.volDownButton,
            self.chUpButton,
            self.chDownButton,
            self.channelIdEdit,
            self.goButton,
        ):
            w.setEnabled(on)

        self.volumeBar.setEnabled(on and not self._tv.muted)
        self.volumeBar.setValue(self._tv.volume)

        if not on:
            self.channelLabel.setText("TV is OFF")
            self.imageLabel.setPixmap(QPixmap())
            self._set_status("", True)
            return

        ch = self._tv.current_channel()
        self.channelLabel.setText(f'{ch["id"]} - {ch["name"]}')

        img_path = self._base_dir / ch["image"]
        pix = QPixmap(str(img_path)) if img_path.exists() else QPixmap()

        if not pix.isNull():
            self.imageLabel.setPixmap(
                pix.scaledToHeight(210, QtCore.Qt.TransformationMode.SmoothTransformation)
            )
        else:
            self.imageLabel.setPixmap(QPixmap())

        self._set_status("Muted", True) if self._tv.muted else self._set_status("", True)