Name:           tegra-cdi
Version:        1
Release:        3%{?dist}
Provides: tegra-xavier-cdi = %{version}-%{release}
Obsoletes: tegra-xavier-cdi < 1-3
Summary:        Compute-only CDI discovery for Xavier NX and AGX
License:        MIT
BuildArch:      noarch
Source0:        tegra-compute.csv
Source1:        90-tegra.conf
Source2:        README.md
Source3:        tegra_cdi.py
Source4:        test_tegra_cdi.py
BuildRequires:  systemd-rpm-macros
BuildRequires:  python3
BuildRequires:  python3dist(pyyaml)
Requires:       python3dist(pyyaml)
Requires:       nvidia-container-toolkit-base >= 1.20.2
Requires:       tegra-l4t-compute
Requires:       tegra-board
Requires:       systemd

%description
Use NVIDIA's CDI refresh service with the R36 nvgpu interface on Tegra194.
The device numbers are resolved on the running board, not baked into the RPM.

%prep
%setup -q -c -T
cp -p %{SOURCE2} %{SOURCE3} %{SOURCE4} %{SOURCE0} .

%build

%check
python3 -B -m unittest -v test_tegra_cdi

%install
install -Dpm0755 %{SOURCE3} %{buildroot}%{_libexecdir}/%{name}
install -Dpm0644 %{SOURCE0} %{buildroot}%{_datadir}/%{name}/tegra-compute.csv
install -Dpm0644 %{SOURCE1} %{buildroot}%{_unitdir}/nvidia-cdi-refresh.service.d/90-tegra.conf

%post
%systemd_post nvidia-cdi-refresh.service

%postun
%systemd_postun nvidia-cdi-refresh.service

%files
%doc README.md
%{_libexecdir}/%{name}
%{_datadir}/%{name}
%{_unitdir}/nvidia-cdi-refresh.service.d/90-tegra.conf

%changelog
* Wed Dec 16 2026 Tegra maintainers - 1-3
- Use the Tegra CDI entry point and service policy

* Tue Dec 15 2026 Xavier maintainers - 1-2
- Select the Host1x render node and verify the staged CDI output
