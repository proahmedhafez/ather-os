Name:           ather-settings
Version:        0.5.0
Release:        1%{?dist}
Summary:        Ather OS settings — a window of our own over the real system
License:        Proprietary
BuildArch:      noarch
Requires:       python3-gobject, gtk4, webkitgtk6.0, glib2, NetworkManager
Requires:       google-noto-sans-arabic-fonts
Source0:        %{name}-%{version}.tar.gz

%description
The settings window of Ather OS: network, appearance and the rest of the
system, in Arabic, RTL, drawn as the approved mockup and driven by the real
machine through nmcli, gsettings, bluetoothctl, wpctl and powerprofilesctl.

%prep
%setup -q

%install
DESTDIR=%{buildroot} PREFIX=%{_prefix} sh install.sh

%files
%{_bindir}/ather-settings
%{_libexecdir}/ather-settings
%{_datadir}/applications/os.ather.Settings.desktop
%dir %{_datadir}/backgrounds/ather
%{_datadir}/backgrounds/ather/ather-2.png
%{_datadir}/backgrounds/ather/ather-3.png
