project('fp6-settings',
  version: '0.0.0',
  meson_version: '>= 1.0',
  license: 'AGPL-3.0-or-later',
)

app_id = 'de.nexumia.Fp6Settings'
fs = import('fs')
gnome = import('gnome')
python = import('python').find_installation('python3')
# The app's own directory, also with a prefix in the home directory: the
# package and the phosh_toolkit it was built with (docs/architecture.md).
pkgdatadir = get_option('datadir') / meson.project_name()

install_data(
  'fp6_settings/__init__.py',
  'fp6_settings/__main__.py',
  'fp6_settings/android.py',
  'fp6_settings/android_group.py',
  'fp6_settings/apps.py',
  'fp6_settings/apps_group.py',
  'fp6_settings/backup.py',
  'fp6_settings/backup_group.py',
  'fp6_settings/calls.py',
  'fp6_settings/calls_group.py',
  'fp6_settings/demo.py',
  'fp6_settings/grants.py',
  'fp6_settings/grants_group.py',
  'fp6_settings/group.py',
  'fp6_settings/host.py',
  'fp6_settings/location.py',
  'fp6_settings/location_group.py',
  'fp6_settings/main.py',
  'fp6_settings/nm_config.py',
  'fp6_settings/preferences.py',
  'fp6_settings/privacy.py',
  'fp6_settings/privacy_group.py',
  'fp6_settings/push.py',
  'fp6_settings/push_config.py',
  'fp6_settings/push_group.py',
  'fp6_settings/push_server_dialog.py',
  'fp6_settings/sim.py',
  'fp6_settings/sim_group.py',
  'fp6_settings/style.css',
  'fp6_settings/units.py',
  'fp6_settings/wifi.py',
  'fp6_settings/wifi_dialog.py',
  'fp6_settings/wifi_group.py',
  'fp6_settings/window.py',
  install_dir: pkgdatadir / 'fp6_settings',
)

config = configuration_data()
config.set('APP_ID', app_id)
config.set('BINDIR', get_option('prefix') / get_option('bindir'))
configure_file(
  input: 'fp6_settings/config.py.in',
  output: 'config.py',
  configuration: config,
  install: true,
  install_dir: pkgdatadir / 'fp6_settings',
)

# phosh-toolkit's shared package, from the submodule at the pinned tag.
if not fs.is_dir('toolkit/lib/phosh_toolkit')
  error('toolkit/ is empty: run "git submodule update --init"')
endif
install_subdir('toolkit/lib/phosh_toolkit',
  install_dir: pkgdatadir,
  exclude_directories: ['__pycache__'],
)
install_data('toolkit/LICENSE',
  install_dir: get_option('datadir') / 'licenses' / meson.project_name() / 'phosh-toolkit')

launcher = configuration_data()
launcher.set('PYTHON', python.full_path())
launcher.set('PKGDATADIR', get_option('prefix') / pkgdatadir)
configure_file(
  input: 'data/fp6-settings.in',
  output: 'fp6-settings',
  configuration: launcher,
  install: true,
  install_dir: get_option('bindir'),
  install_mode: 'rwxr-xr-x',
)

# The clean-up of file access: a command for the user and the user units
# that run it daily. Below the data directory, where the user manager
# looks for units with a prefix in the home directory (~/.local/share)
# as well as with /usr and /usr/local; the timer is enabled by the app's
# switch, not here (docs/settings.md).
install_data('host/fp6-doc-grants',
  install_dir: get_option('bindir'),
  install_mode: 'rwxr-xr-x',
)
userunitdir = get_option('datadir') / 'systemd' / 'user'
configure_file(
  input: 'data/systemd/fp6-doc-grants.service.in',
  output: 'fp6-doc-grants.service',
  configuration: config,
  install: true,
  install_dir: userunitdir,
)
install_data('data/systemd/fp6-doc-grants.timer', install_dir: userunitdir)

desktop = files('data' / app_id + '.desktop')
metainfo = files('data' / app_id + '.metainfo.xml')
install_data(desktop, install_dir: get_option('datadir') / 'applications')
install_data(metainfo, install_dir: get_option('datadir') / 'metainfo')
install_data('data/icons/hicolor/scalable/apps' / app_id + '.svg',
  install_dir: get_option('datadir') / 'icons/hicolor/scalable/apps')
if get_option('polkit')
  install_data('data' / app_id + '.policy', install_dir: '/usr/share/polkit-1/actions')
endif

# A running shell only sees a new icon and launcher after these.
gnome.post_install(gtk_update_icon_cache: true, update_desktop_database: true)

desktop_file_validate = find_program('desktop-file-validate', required: false)
if desktop_file_validate.found()
  test('validate-desktop', desktop_file_validate, args: [desktop])
endif
appstreamcli = find_program('appstreamcli', required: false)
if appstreamcli.found()
  test('validate-metainfo', appstreamcli, args: ['validate', '--no-net', metainfo])
endif
