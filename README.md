# ReVanced Patches Maintenance

A personal maintenance build pipeline for the official ReVanced Patches `dev` branch.

## What this repository does

- Fetches the official source from [ReVanced/revanced-patches](https://gitlab.com/ReVanced/revanced-patches), branch `dev`.
- Builds the Android patch bundle using the upstream Gradle task.
- Publishes the resulting build files as a GitHub Actions artifact.

This repository currently tracks upstream at build time; it does not duplicate the full upstream source tree. The upstream source remains the source of truth.

## Build

1. Open **Actions**.
2. Select **Build ReVanced Patches**.
3. Select **Run workflow**.
4. Wait for the workflow to finish.
5. Download the `revanced-patches` artifact from the run.

The output is a ReVanced patch bundle (`.rvp`), **not** an installable YouTube APK.

## YouTube APK builds

An APK build needs a compatible YouTube APK supplied by the user, plus the patch bundle, ReVanced CLI, and any required integrations. This workflow does not download or redistribute YouTube APKs. A separate, explicit APK-patching workflow will be added after its input and signing approach are settled.

## Playback issue being investigated

The reported symptom is playback stopping at about 60 seconds on YouTube 20.40.45 with ReVanced Patches 6.2.1. Upstream merge request [!6983](https://gitlab.com/ReVanced/revanced-patches/-/merge_requests/6983) was merged into `dev` and documents a fix for fallback stream responses that contain only SABR formats and incomplete quality ladders.

A successful source build does not by itself prove the patched app works on a particular device/client. Test the resulting patches with a user-provided APK and verify playback on-device.

## Upstream and licensing

- Upstream: https://gitlab.com/ReVanced/revanced-patches
- Branch: `dev`
- This project is intended for personal maintenance and testing.
- ReVanced Patches is licensed under GPL-3.0. Any redistributed modified source or binaries must comply with the upstream license and notices. See the upstream repository for the authoritative license and contribution requirements.
