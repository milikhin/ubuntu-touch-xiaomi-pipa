# Ubuntu Touch for Xiaomi Pad 6 (pipa)

Ubuntu Touch port for the Xiaomi Pad 6 (codename: pipa) based on **Halium 11**.

## Status

| Feature      | Status |
|--------------|--------|
| Boot         | Working |
| Display      | Working |
| Touch        | Working |
| WiFi         | Working |
| Bluetooth    | Finds devices (pairing not yet tested on Halium 11) |
| Audio        | Working (droid HAL) |
| Camera       | Working, including video (AAL+; photo quality below stock MIUI) |
| OpenStore    | Working |
| Torch        | Working |
| Battery      | Working |
| Sensors      | Working |

Tested on UT 24.04-2.x (Halium 11) with kernel from [linux-android-xiaomi-pipa](https://github.com/milikhin/linux-android-xiaomi-pipa) (`halium-11` branch).

## Device overlay

Files in `overlay/system/` are merged into the system image during build:

| Area | Config | Notes |
|------|--------|-------|
| Display | `devices/pipa.yaml` | Lomiri tablet config (2880×1800, landscape) |
| Display | `ubuntu-touch-session.d/android.conf` | GridUnit 20, DPR 2.0 |
| Audio | `etc/pulse/touch.pa` | Stock config with the droid HIDL helper enabled |
| Audio | `pipa-droid-audio.conf` | PulseAudio droid HAL env at session start |
| WiFi | `pipa-boot-wlan.service` + `.path` | Power on cnss via `/dev/wlan` at boot |
| WiFi | `NetworkManager/conf.d/` | DHCP timeout, ignore duplicate cnss ifaces |
| WiFi | `systemd/network/10-pipa-wlan.link` | Keep kernel names (`wlan0`), so the duplicate cnss ifaces are really ignored |
| WiFi | `dispatcher.d/90-pipa-networking` | Adds the routes that the kernel rejects from NetworkManager |
| Bluetooth | `bluebinder.service.d/timeout.conf` | Reduce start timeout 120s→10s |
| Camera | Stock HAL (no CamX overrides) | CamX tuning breaks AAL+ preview on Halium |
| Torch | `pipa-flashlight-trigger.service` | torch0_trigger sysfs permissions |
| Input | `udev/rules.d/70-pipa.rules` | Qualcomm SM8250 device permissions |
| Power | `repowerd.service.d/after-sensorfwd.conf` | Start after sensorfwd so autobrightness finds the light sensor |
| Power | `repowerd/device-configs/config-pipa.xml` | Brightness limits and autobrightness curve |
| USB | `usb-moded` cleanup + device VID/PID | Gadget cleanup on disconnect |
| Android HAL | `gbinder.conf` | ApiLevel=30 |
| Android HAL | `halium-overlay/system/etc/ueventd.rc` | Halium 11 rules plus those from HyperOS, which Halium 11 does not find by itself |
| Android HAL | `halium-overlay/vendor/bin/vndservicemanager` | HyperOS binary without two SELinux checks (SELinux is off on UT), made with [patch-vndservicemanager.py](scripts/patch-vndservicemanager.py) |
| Android HAL | `halium-overlay/vendor/firmware/wlan/qca_cld/` | Links to the WiFi config and MAC address, where the kernel driver looks for them |
| Android HAL | `halium-overlay/vendor/etc/init/` | Turns off mi_thermald, the HyperOS USB setup (crashes the kernel together with usb-moded) and a Bluetooth factory test (blocks bluebinder) |
| Systemd | `faster_stop_timeout.conf` | 10s stop timeout |

The Android `vendor` and `odm` files are not part of the image: Ubuntu Touch uses the partitions
of the HyperOS version installed on the tablet. The files in `halium-overlay/` were made for
OS2.0.15.0 (`OS2.0.15.0.UMZRUXM`), other versions may need changes there.

## Known limitations

- **Camera quality** is functional but does not match MIUI (no Xiaomi AI/ISP stack on UT).
- **Kernel** rejects the routes NetworkManager adds (`0.0.0.0` gateway), so a dispatcher script adds them instead.

## Prerequisites

- Xiaomi Pad 6 with unlocked bootloader and HyperOS OS2.0.15.0 installed (Android 14; other versions are
  untested, and their `vendor` and `odm` partitions are used by Ubuntu Touch)
- The full fastboot ROM for the installed HyperOS version: it contains the `vbmeta.img` used
  below and is the way back to HyperOS
- ADB and fastboot tools

## Building

GitHub Actions builds everything on push to `halium-11`. The flashable images are in the
`devel-flashable-output` artifact, inside `ubuntu-touch-pipa-fastboot-flashable.zip`.

To build locally on Ubuntu 22.04, install the packages listed in
[build.yml](.github/workflows/build.yml), then:

```bash
git clone -b halium-11 https://github.com/milikhin/ubuntu-touch-xiaomi-pipa
cd ubuntu-touch-xiaomi-pipa

# Kernel and device tarball: out/device_pipa.tar.xz
./build.sh

# Flashable images: out_devel/ubuntu-touch-pipa-fastboot-flashable.zip
./build/prepare-fake-ota.sh out/device_pipa.tar.xz ota
mkdir -p out_devel
./build/system-image-from-ota.sh ota/ubuntu_command out_devel
./scripts/make-fastboot-flashable-zip.sh out_devel
```

Use the `boot.img` from inside the zip: the one next to it does not have the kernel parameter
that points to the system partition.

## Installation

> **WARNING**: This erases the existing OS and all data on the tablet.

Unzip `ubuntu-touch-pipa-fastboot-flashable.zip` and run these commands from its folder one at a
time. Stop at any error.

```bash
# system goes first: fastbootd is part of the stock boot image that is replaced later
adb reboot fastboot
fastboot getvar is-userspace     # must say "yes"
fastboot getvar current-slot     # must say "a"

# Makes room for the 6 GB system image
fastboot delete-logical-partition product_a
fastboot flash system_a system.img

fastboot reboot bootloader
fastboot flash boot_a boot.img
fastboot flash dtbo_a dtbo.img
fastboot --disable-verity --disable-verification flash vbmeta_a /path/to/stock/vbmeta.img
fastboot format:ext4 userdata
fastboot reboot
```

These steps were only tested with slot `a` active. There is no recovery partition on this device.

To go back to HyperOS, run `flash_all.sh` from the fastboot ROM. Do not use `flash_all_lock.sh`,
which also locks the bootloader.

### First boot

First boot may take several minutes. After booting:
1. Follow the on-device setup wizard
2. Connect to WiFi (hidden networks: pin BSSID in NM settings for faster connect)

UBports has no update channel for this device, so System Settings will not offer updates. Flash a newer build instead.

## Resources

- **Kernel source**: [linux-android-xiaomi-pipa](https://github.com/milikhin/linux-android-xiaomi-pipa) (branch: `halium-11`), a fork of
  [aymanrgab/linux-android-xiaomi-pipa](https://github.com/aymanrgab/linux-android-xiaomi-pipa) (branch: `droidian`) with an
  AppArmor fix: without it `media-hub` crashes, and so does the camera app
- **Droidian port** (base for configs): [adaptation-droidian-pipa](https://github.com/aymanrgab/adaptation-droidian-pipa)
- **Reference ports**: [google-eos](https://gitlab.com/ubports/porting/community-ports/android13/google-eos/google-eos), [oneplus-salami](https://gitlab.com/ubports/porting/community-ports/android13/oneplus-11/oneplus-salami)
- **Device**: Xiaomi Pad 6 (pipa) — SM8250 (Snapdragon 870), 11" 2880×1800 144Hz, 6/8GB RAM

## Credits

- Based on the working [Droidian port](https://github.com/aymanrgab/droidian-images-xiaomi-pipa) by @aymanrgab
- UBports community for build tools and documentation
- Halium project for Android compatibility layer
