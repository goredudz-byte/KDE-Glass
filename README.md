# KDE Glass • Arch Linux migration tools 0.1.1

Experimental tools for capturing and rebuilding the Modern and GlassX Plasma sessions. A working source laptop is required. Run `bash install.sh plan both` to preview dependencies. This community project is independent of KDE.

## License

GNU Library General Public License version 2 only (`LGPL-2.0-only`, see [LICENSE](LICENSE)) covers the original migration tools and documentation here. External dependencies and all material collected by capture retain their respective terms. Never commit a private capture.

## Requirements

Run as a regular user. Requires current Arch, Python 3.11+, git and Bash. Use only with trusted local desktop settings and sources. The kit ships without desktop assets, patches or personal settings. Keep the generated payload private. It includes custom executable code, launcher commands, wallpaper, local paths, shortcuts and possibly personal widget settings. Review before sharing. No browser history, saved logins, cookies or Firefox profile database are requested. Review licenses separately before distribution.

## Original laptop
Extract the kit. In its directory run
    bash install.sh capture
    bash install.sh verify
    cd ..
    tar -czf "$HOME/glass-private.tar.gz" KDE-Glass
Capture reads both profiles, the two session scripts and desktop entries, and local tracked files including edits from six Git working trees. Untracked files and submodules are omitted. Review warnings for needed additions. Capture does not change the running desktop. Check the copied session scripts, menu helpers and launcher Exec lines for external paths. Copy the tarball privately to the target.

## Destination
Start with a working Arch Wayland setup, sudo access, sufficient disk space to compile KDE and an existing login manager. Use a clean account with no previous Glass sessions. Extract the private tarball in a new directory and enter KDE-Glass. Run
    bash install.sh verify
    bash install.sh plan both
    JOBS=3 bash install.sh install both
Choose modern or glassx instead of both for a single edition. Choose both initially to use the shared Discover install. The installer runs a full pacman upgrade, installs dependencies, offers reviewed AUR builds as your user and builds native code locally. Check the entire AUR directory before approving. Stock system AppGrid is installed for its supporting files, with the custom plugin installed per profile. No automatic display manager changes, boot changes or Flatpak app installs. Session entries are machine-wide and intended for the user with the installed profiles. Log out and select the desired session. Check the panel, file search, dock, effects, app launchers and a second login for each edition.

## Removing
From stock Plasma run
    bash install.sh uninstall both
Only kit-receipted sessions are removed. User profiles are moved under ~/.local/state/kde-glass-kit. Pacman upgrades, packages, AUR packages and build caches remain. Existing installations are refused to protect the original setup.

## Limits
Audit baseline Plasma 6.8.4, Qt 6.12.1, Frameworks 6.33. library-owners.txt is an inventory of 130 linked package owners, not a package lock. Versions may drift. Clean Arch compilation and live logins have not been validated. CMake can require additional build-only packages. Source snapshots omit Git metadata. The kit copies selected settings and artwork, not arbitrary external scripts, source-home files, third-party app data or external executables. Search for personal paths in the staged files. Existing session scripts control plugin search paths. Firefox CSS is included when present. Launch its separate profile manually with firefox --no-remote --profile "$HOME/.local/share/kde-glassx/firefox-classic/profile" after installing GlassX if the dock uses ordinary Firefox. Checksums detect accidental changes, not malicious modifications.
