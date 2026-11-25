# Copyright (c) 2026
# All rights reserved.
#
# Redistribution and use in source and binary forms, with or without
# modification, are permitted provided that the following conditions
# are met:
#
#   * Redistributions of source code must retain the above copyright
#     notice, this list of conditions and the following disclaimer.
#   * Redistributions in binary form must reproduce the above
#     copyright notice, this list of conditions and the following
#     disclaimer in the documentation and/or other materials provided
#     with the distribution.
#   * Neither the name of the copyright holder nor the names of its
#     contributors may be used to endorse or promote products derived
#     from this software without specific prior written permission.
#
# THIS SOFTWARE IS PROVIDED BY THE COPYRIGHT HOLDERS AND CONTRIBUTORS
# "AS IS" AND ANY EXPRESS OR IMPLIED WARRANTIES, INCLUDING, BUT NOT
# LIMITED TO, THE IMPLIED WARRANTIES OF MERCHANTABILITY AND FITNESS FOR
# A PARTICULAR PURPOSE ARE DISCLAIMED. IN NO EVENT SHALL THE COPYRIGHT
# HOLDER OR CONTRIBUTORS BE LIABLE FOR ANY DIRECT, INDIRECT, INCIDENTAL,
# SPECIAL, EXEMPLARY, OR CONSEQUENTIAL DAMAGES (INCLUDING, BUT NOT
# LIMITED TO, PROCUREMENT OF SUBSTITUTE GOODS OR SERVICES; LOSS OF USE,
# DATA, OR PROFITS; OR BUSINESS INTERRUPTION) HOWEVER CAUSED AND ON ANY
# THEORY OF LIABILITY, WHETHER IN CONTRACT, STRICT LIABILITY, OR TORT
# (INCLUDING NEGLIGENCE OR OTHERWISE) ARISING IN ANY WAY OUT OF THE USE
# OF THIS SOFTWARE, EVEN IF ADVISED OF THE POSSIBILITY OF SUCH DAMAGE.

import pytest

from python_qt_binding.QtCore import QSettings, Qt
from python_qt_binding.QtWidgets import QApplication, QToolBar

from qt_gui.main_window import MainWindow
from qt_gui.settings import Settings
from qt_gui.settings_proxy import SettingsProxy

# a QVariant blob of an unknown user type 'Qt::ToolBarArea' as written by
# Qt bindings storing the toolbar area enum instead of an integer; reading
# it fails with 'QVariant::load: unknown user type with name
# Qt::ToolBarArea' and yields None
VARIANT_UNKNOWN_USER_TYPE = \
    r'@Variant(\0\0\0\x7f\0\0\0\xfQt::ToolBarArea\0\0\0\b)'


@pytest.fixture(scope='session')
def qapp():
    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    return app


def _make_settings(ini_path):
    qsettings = QSettings(str(ini_path), QSettings.IniFormat)
    qsettings.setFallbacksEnabled(False)
    proxy = SettingsProxy(qsettings)
    return (qsettings,
            Settings(proxy, 'global'),
            Settings(proxy, 'perspective/Default'))


def _make_main_window(area):
    window = MainWindow()
    toolbar = QToolBar(window)
    toolbar.setObjectName('TestToolbar')
    window.addToolBar(area, toolbar)
    return window, toolbar


def _write_ini(path, toolbar_value=None):
    lines = ['[perspective]',
             'Default\\mainwindow\\state=@ByteArray()']
    if toolbar_value is not None:
        lines.append('Default\\mainwindow\\toolbar_areas\\TestToolbar=%s' %
                     toolbar_value)
    path.write_text('\n'.join(lines) + '\n')


def test_save_state_stores_toolbar_area_as_int(tmp_path, qapp):
    ini_path = tmp_path / 'rqt_gui.ini'
    qsettings, global_settings, perspective_settings = _make_settings(ini_path)
    window, _ = _make_main_window(Qt.BottomToolBarArea)
    window.save_settings(global_settings, perspective_settings)
    qsettings.sync()

    content = ini_path.read_text()
    assert 'toolbar_areas\\TestToolbar=8' in content
    assert 'TestToolbar=@Variant' not in content
    assert 'TestToolbar=@Invalid' not in content


def test_restore_moves_toolbar_to_stored_area(tmp_path, qapp):
    ini_path = tmp_path / 'rqt_gui.ini'
    _write_ini(ini_path, '8')  # Qt.BottomToolBarArea
    _, global_settings, perspective_settings = _make_settings(ini_path)
    window, toolbar = _make_main_window(Qt.TopToolBarArea)
    window.restore_settings(global_settings, perspective_settings)

    window.restore_state()

    assert int(window.toolBarArea(toolbar)) == int(Qt.BottomToolBarArea)


def test_restore_without_stored_area_leaves_toolbar(tmp_path, qapp):
    ini_path = tmp_path / 'rqt_gui.ini'
    _write_ini(ini_path)
    _, global_settings, perspective_settings = _make_settings(ini_path)
    window, toolbar = _make_main_window(Qt.TopToolBarArea)
    window.restore_settings(global_settings, perspective_settings)

    window.restore_state()

    assert int(window.toolBarArea(toolbar)) == int(Qt.TopToolBarArea)


def test_restore_with_invalid_value_leaves_toolbar(tmp_path, qapp):
    ini_path = tmp_path / 'rqt_gui.ini'
    _write_ini(ini_path, '@Invalid()')
    _, global_settings, perspective_settings = _make_settings(ini_path)
    window, toolbar = _make_main_window(Qt.TopToolBarArea)
    window.restore_settings(global_settings, perspective_settings)

    window.restore_state()

    assert int(window.toolBarArea(toolbar)) == int(Qt.TopToolBarArea)


def test_restore_with_unknown_user_type_leaves_toolbar(tmp_path, qapp):
    ini_path = tmp_path / 'rqt_gui.ini'
    _write_ini(ini_path, VARIANT_UNKNOWN_USER_TYPE)
    _, global_settings, perspective_settings = _make_settings(ini_path)
    window, toolbar = _make_main_window(Qt.TopToolBarArea)
    window.restore_settings(global_settings, perspective_settings)

    window.restore_state()

    assert int(window.toolBarArea(toolbar)) == int(Qt.TopToolBarArea)


def test_restore_with_garbage_value_leaves_toolbar(tmp_path, qapp):
    ini_path = tmp_path / 'rqt_gui.ini'
    _write_ini(ini_path, 'not-a-number')
    _, global_settings, perspective_settings = _make_settings(ini_path)
    window, toolbar = _make_main_window(Qt.TopToolBarArea)
    window.restore_settings(global_settings, perspective_settings)

    window.restore_state()

    assert int(window.toolBarArea(toolbar)) == int(Qt.TopToolBarArea)
