Name:           ather-files
Version:        0.1.0
Release:        1%{?dist}
Summary:        Ather OS files — the file manager, in the settings language
License:        Proprietary
BuildArch:      noarch
Requires:       python3-gobject, gtk4, webkitgtk6.0, glib2, xdg-utils
Requires:       google-noto-sans-arabic-fonts
Source0:        %{name}-%{version}.tar.gz

%description
The file manager of Ather OS: the approved mockup's window, drawn in WebKit,
over the real filesystem. Browsing, grid and list, selection, cut/copy/paste,
rename, trash, search, properties and an image viewer.

%prep
%setup -q

%install
DESTDIR=%{buildroot} PREFIX=%{_prefix} sh install.sh

%files
%{_bindir}/ather-files
%{_libexecdir}/ather-files
%{_datadir}/applications/os.ather.Files.desktop
