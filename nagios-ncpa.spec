#
# Conditional build:
%bcond_without	tests	# unit tests

Summary:	A Cross Platform Monitoring Agent
Summary(pl.UTF-8):	Wieloplatformowy agent monitorujący
Name:		nagios-ncpa
Version:	3.5.1
Release:	1
# License states that NCPA can be used only with Nagios LLC products (#6 in LICENSE.rst)
License:	NOSL v1.3
Group:		Networking
Source0:	https://github.com/NagiosEnterprises/ncpa/archive/v%{version}/ncpa-%{version}.tar.gz
# Source0-md5:	6a3334de58aac88d0d574f06917c9963
Source1:	%{name}.init
Source2:	%{name}.service
Source3:	%{name}.tmpfiles
Patch0:		%{name}-paths.patch
URL:		https://www.nagios.org/ncpa/
%if %{with tests}
BuildRequires:	python3-cryptography
BuildRequires:	python3-flask
BuildRequires:	python3-gevent
BuildRequires:	python3-gevent-websocket
BuildRequires:	python3-jinja2
BuildRequires:	python3-psutil
BuildRequires:	python3-requests
%endif
BuildRequires:	python3-modules >= 1:3.9
BuildRequires:	rpmbuild(macros) >= 1.671
BuildRequires:	sed >= 4.0
Requires(post,preun):	/sbin/chkconfig
Requires(post,preun,postun):	systemd-units >= 38
Requires:	nagios-common
Requires:	python3-cryptography
Requires:	python3-flask
Requires:	python3-gevent
Requires:	python3-gevent-websocket
Requires:	python3-jinja2
Requires:	python3-modules >= 1:3.9
Requires:	python3-psutil
Requires:	python3-requests
Requires:	python3-werkzeug
Requires:	rc-scripts
Requires:	systemd-units >= 38
BuildArch:	noarch
BuildRoot:	%{tmpdir}/%{name}-%{version}-root-%(id -u -n)

%define		_appdir		%{_datadir}/ncpa
%define		_sysconfdir	/etc/ncpa
%define		plugindir	%{_prefix}/lib/nagios/plugins

%description
NCPA (Nagios Cross-Platform Agent) is a monitoring agent with a web
interface and a JSON API. It returns system metrics to active checks
made with check_ncpa.py, runs Nagios plugins and can send passive
check results to NRDP.

%description -l pl.UTF-8
NCPA (Nagios Cross-Platform Agent) to agent monitorujący z interfejsem
WWW i API w formacie JSON. Udostępnia dane o systemie aktywnym testom
wykonywanym przez check_ncpa.py, uruchamia wtyczki Nagiosa i potrafi
wysyłać wyniki testów pasywnych do NRDP.

%package -n nagios-plugin-check_ncpa
Summary:	Nagios plugin to query NCPA agents
Summary(pl.UTF-8):	Wtyczka Nagiosa odpytująca agentów NCPA
Group:		Networking
Requires:	nagios-common
Requires:	python3-modules >= 1:3.9

%description -n nagios-plugin-check_ncpa
Nagios plugin to query NCPA agents.

%description -n nagios-plugin-check_ncpa -l pl.UTF-8
Wtyczka Nagiosa odpytująca agentów NCPA.

%prep
%setup -q -n ncpa-%{version}
%patch -P0 -p1

%build
%if %{with tests}
%{__python3} -m unittest discover -s test -p 'test_*.py' -v
%endif

%install
rm -rf $RPM_BUILD_ROOT
install -d $RPM_BUILD_ROOT{%{_sysconfdir},%{_appdir},%{plugindir}} \
	$RPM_BUILD_ROOT{/etc/rc.d/init.d,%{systemdunitdir},%{systemdtmpfilesdir}} \
	$RPM_BUILD_ROOT/var/{lib,log,run}/ncpa

cp -a agent/{listener,passive,process} $RPM_BUILD_ROOT%{_appdir}
install -p agent/ncpa.py $RPM_BUILD_ROOT%{_appdir}
%{__sed} -i -e '1s,/usr/bin/env python3,%{__python3},' $RPM_BUILD_ROOT%{_appdir}/ncpa.py
# the daemon finds a running instance by the process name "ncpa"
ln -s ncpa.py $RPM_BUILD_ROOT%{_appdir}/ncpa
cp -p agent/etc/ncpa.cfg $RPM_BUILD_ROOT%{_sysconfdir}
cp -a agent/etc/ncpa.cfg.d $RPM_BUILD_ROOT%{_sysconfdir}

# configuration, certificate and database are looked up next to the program
ln -s %{_sysconfdir} $RPM_BUILD_ROOT%{_appdir}/etc
ln -s /var/lib/ncpa $RPM_BUILD_ROOT%{_appdir}/var

install -p client/check_ncpa.py $RPM_BUILD_ROOT%{plugindir}
%{__sed} -i -e '1s,/usr/bin/env python,%{__python3},' $RPM_BUILD_ROOT%{plugindir}/check_ncpa.py

install -p %{SOURCE1} $RPM_BUILD_ROOT/etc/rc.d/init.d/ncpa
cp -p %{SOURCE2} $RPM_BUILD_ROOT%{systemdunitdir}/ncpa.service
cp -p %{SOURCE3} $RPM_BUILD_ROOT%{systemdtmpfilesdir}/ncpa.conf

%py3_comp $RPM_BUILD_ROOT%{_appdir}
%py3_ocomp $RPM_BUILD_ROOT%{_appdir}

%clean
rm -rf $RPM_BUILD_ROOT

%post
/sbin/chkconfig --add ncpa
%service ncpa restart
%systemd_post ncpa.service

%preun
if [ "$1" = "0" ]; then
	%service ncpa stop
	/sbin/chkconfig --del ncpa
fi
%systemd_preun ncpa.service

%postun
%systemd_reload

%files
%defattr(644,root,root,755)
%doc CHANGES.rst CONTRIBUTING.rst LICENSE.rst README.rst
# the web interface saves changes to the configuration
%dir %attr(750,root,nagios) %{_sysconfdir}
%attr(660,root,nagios) %config(noreplace) %verify(not md5 mtime size) %{_sysconfdir}/ncpa.cfg
%dir %attr(770,root,nagios) %{_sysconfdir}/ncpa.cfg.d
%attr(660,root,nagios) %config(noreplace) %verify(not md5 mtime size) %{_sysconfdir}/ncpa.cfg.d/example.cfg
%{_sysconfdir}/ncpa.cfg.d/README.txt
%attr(754,root,root) /etc/rc.d/init.d/ncpa
%{systemdunitdir}/ncpa.service
%{systemdtmpfilesdir}/ncpa.conf
%dir %{_appdir}
%{_appdir}/__pycache__
%{_appdir}/ncpa
%attr(755,root,root) %{_appdir}/ncpa.py
%{_appdir}/etc
%{_appdir}/listener
%{_appdir}/passive
%{_appdir}/process
%{_appdir}/var
%dir %attr(750,nagios,nagios) /var/lib/ncpa
%dir %attr(750,nagios,nagios) /var/log/ncpa
%dir %attr(755,nagios,nagios) /var/run/ncpa

%files -n nagios-plugin-check_ncpa
%defattr(644,root,root,755)
%attr(755,root,root) %{plugindir}/check_ncpa.py
