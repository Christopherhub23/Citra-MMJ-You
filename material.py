import re, pathlib
M = pathlib.Path('src/android/app/src/main')
J, R = M/'java/org/citra/emu', M/'res'

def sub(path, old, new, count=1):
    t = path.read_text(encoding='utf-8')
    assert old in t, f'No encontré {old!r} en {path}'
    path.write_text(t.replace(old, new, count), encoding='utf-8')

# Librerías
G = pathlib.Path('src/android/app/build.gradle')
sub(G, 'compileSdkVersion 31', 'compileSdkVersion 35')
sub(G, 'appcompat:1.4.0', 'appcompat:1.7.0')
sub(G, 'material:1.4.0', 'material:1.12.0')
sub(G, 'dependencies {', "dependencies {\n    implementation platform('org.jetbrains.kotlin:kotlin-bom:1.8.22')")

# Colores dinámicos
(J/'CitraApp.java').write_text('''package org.citra.emu;

import android.app.Application;
import com.google.android.material.color.DynamicColors;

public class CitraApp extends Application {
    @Override
    public void onCreate() {
        super.onCreate();
        DynamicColors.applyToActivitiesIfAvailable(this);
    }
}
''')
sub(M/'AndroidManifest.xml', '<application', '<application\n        android:name="org.citra.emu.CitraApp"')

# Temas Material 3
S = R/'values/styles.xml'
t = S.read_text(encoding='utf-8')
t = t.replace('parent="Theme.AppCompat.DayNight.NoActionBar"', 'parent="Theme.Material3.DayNight.NoActionBar"')
for name in ('android:textColor">@color/foreground_color', 'colorPrimary">@color/citra_orange',
             'colorPrimaryDark">@color/citra_orange', 'colorAccent">@color/citra_accent',
             'colorSurface">@color/background_color', 'android:buttonBarButtonStyle">@style/AlertDialog.Button'):
    head, sep, tail = t.partition('<style name="NNF_BaseTheme"')
    head = re.sub(r'\s*<item name="%s</item>' % re.escape(name), '', head)
    t = head + sep + tail
t = t.replace('Widget.MaterialComponents.BottomSheet.Modal', 'Widget.Material3.BottomSheet.Modal')
t = t.replace('ThemeOverlay.MaterialComponents.BottomSheetDialog', 'ThemeOverlay.Material3.BottomSheetDialog')
S.write_text(t, encoding='utf-8')

# Barras superiores
for p in R.glob('layout*/*.xml'):
    t = p.read_text(encoding='utf-8')
    t = re.sub(r'\s*android:theme="@style/ThemeOverlay\.AppCompat\.Dark\.ActionBar"', '', t)
    t = re.sub(r'\s*app:popupTheme="[^"]*"', '', t)
    t = t.replace('?attr/colorPrimary"', '?attr/colorSurface"')
    p.write_text(t, encoding='utf-8')
sub(R/'layout/main_tab_item.xml', '@color/citra_accent_white', '?attr/colorOnSurface')

# Interruptores
sub(R/'layout/list_item_setting_checkbox.xml', '<CheckBox', '<com.google.android.material.materialswitch.MaterialSwitch')
H = J/'settings/viewholder/CheckBoxSettingViewHolder.java'
sub(H, 'import android.widget.CheckBox;', 'import android.widget.CompoundButton;')
sub(H, 'private CheckBox mCheckbox;', 'private CompoundButton mCheckbox;')

# Juegos en tarjetas
C = R/'layout/card_game.xml'
t = C.read_text(encoding='utf-8')
inner = t[t.index('    <RelativeLayout\n        android:id="@+id/layout_group"'):t.index('    <View')]
C.write_text('''<?xml version="1.0" encoding="utf-8"?>
<com.google.android.material.card.MaterialCardView
    xmlns:android="http://schemas.android.com/apk/res/android"
    xmlns:app="http://schemas.android.com/apk/res-auto"
    xmlns:tools="http://schemas.android.com/tools"
    style="?attr/materialCardViewFilledStyle"
    android:layout_width="match_parent"
    android:layout_height="wrap_content"
    android:layout_marginHorizontal="12dp"
    android:layout_marginVertical="4dp"
    android:focusable="true"
    android:clickable="true"
    app:cardCornerRadius="16dp">
''' + inner + '</com.google.android.material.card.MaterialCardView>\n', encoding='utf-8')

# Ajustes por categorías, como Azahar
cats = [('GENERAL', 'General'), ('SYSTEM', 'Sistema'), ('CAMERA', 'Cámara'), ('CONTROLS', 'Controles'),
        ('GRAPHICS', 'Gráficos'), ('LAYOUT', 'Diseño'), ('AUDIO', 'Audio')]
english = dict(GENERAL='General', SYSTEM='System', CAMERA='Camera', CONTROLS='Controls',
               GRAPHICS='Graphics', LAYOUT='Layout', AUDIO='Audio')
for folder, names in (('values', english), ('values-es', dict(cats))):
    sub(R/folder/'strings.xml', '</resources>', ''.join(
        f'    <string name="cat_{k.lower()}">{v}</string>\n' for k, v in names.items()) + '</resources>')

extra = ', '.join(f'{k}("{k.title()}")' for k, _ in cats if k != 'CONTROLS')
sub(J/'settings/MenuTag.java', 'INPUT("Input");', f'INPUT("Input"), {extra};')

F = J/'settings/SettingsFragment.java'
sub(F, 'import org.citra.emu.settings.view.StringSingleChoiceSetting;',
       'import org.citra.emu.settings.view.StringSingleChoiceSetting;\nimport org.citra.emu.settings.view.SubmenuSetting;')
sub(F, '        recyclerView.addItemDecoration(new DividerItemDecoration(lineDivider));\n', '')
sub(F, '        Drawable lineDivider = getContext().getDrawable(R.drawable.line_divider);\n', '')
sub(F, 'import android.graphics.drawable.Drawable;\n', '')
sub(F, 'import com.nononsenseapps.filepicker.DividerItemDecoration;\n', '')
sub(F, 'mSettingsList = loadSettingsList();', '''mSettingsList = mMenuTag == MenuTag.CONFIG
                    ? loadCategories() : filterCategory(loadSettingsList());''')
rows = '\n'.join(
    f'        sl.add(new SubmenuSetting(null, null, R.string.cat_{k.lower()}, 0, MenuTag.{"INPUT" if k == "CONTROLS" else k}));'
    for k, _ in cats)
sub(F, '    private ArrayList<SettingsItem> loadSettingsList() {', '''    private ArrayList<SettingsItem> loadCategories() {
        ArrayList<SettingsItem> sl = new ArrayList<>();
''' + rows + '''
        return sl;
    }

    private static MenuTag categoryOf(String key) {
        switch (key) {
            case SettingsFile.KEY_USE_GAME_CONFIG:
            case SettingsFile.KEY_FRAME_LIMIT:
            case SettingsFile.KEY_SHOW_FPS:
            case SettingsFile.KEY_BAIDU_OCR_KEY:
            case SettingsFile.KEY_BAIDU_OCR_SECRET:
                return MenuTag.GENERAL;
            case SettingsFile.KEY_IS_NEW_3DS:
            case SettingsFile.KEY_SYSTEM_REGION:
            case SettingsFile.KEY_SYSTEM_LANGUAGE:
            case SettingsFile.KEY_SHARED_FONT_TYPE:
            case SettingsFile.KEY_USE_CPU_JIT:
            case SettingsFile.KEY_CPU_USAGE_LIMIT:
                return MenuTag.SYSTEM;
            case SettingsFile.KEY_LAYOUT_OPTION:
            case SettingsFile.KEY_FACTOR_3D:
            case SettingsFile.KEY_THEME_PACKAGE:
                return MenuTag.LAYOUT;
            case SettingsFile.KEY_AUDIO_OUTPUT_TYPE:
            case SettingsFile.KEY_AUDIO_STRETCHING:
            case SettingsFile.KEY_AUDIO_INPUT_TYPE:
                return MenuTag.AUDIO;
            case SettingsFile.KEY_CAMERA_TYPE:
                return MenuTag.CAMERA;
            default:
                return MenuTag.GRAPHICS;
        }
    }

    private ArrayList<SettingsItem> filterCategory(ArrayList<SettingsItem> all) {
        ArrayList<SettingsItem> sl = new ArrayList<>();
        for (SettingsItem item : all) {
            if (item.getKey() != null && categoryOf(item.getKey()) == mMenuTag) {
                sl.add(item);
            }
        }
        return sl;
    }

    private ArrayList<SettingsItem> loadSettingsList() {''')

# Barra lateral
(R/'drawable/ic_menu.xml').write_text('''<vector xmlns:android="http://schemas.android.com/apk/res/android"
    android:width="24dp" android:height="24dp" android:viewportWidth="24" android:viewportHeight="24"
    android:tint="?attr/colorOnSurface">
    <path android:fillColor="#FFFFFFFF" android:pathData="M3,18h18v-2H3v2zM3,13h18v-2H3v2zM3,6v2h18V6H3z"/>
</vector>
''', encoding='utf-8')

A = R/'layout/activity_main.xml'
t = A.read_text(encoding='utf-8')
t = re.sub(r'\s*app:menu="@menu/menu_main"', '\n            app:navigationIcon="@drawable/ic_menu"', t)
start = t.index('<androidx.coordinatorlayout')
head, body = t[:start], t[start:]
body = re.sub(r'\s*xmlns:\w+="[^"]*"', '', body)
A.write_text(head + '''<androidx.drawerlayout.widget.DrawerLayout
    xmlns:android="http://schemas.android.com/apk/res/android"
    xmlns:app="http://schemas.android.com/apk/res-auto"
    android:id="@+id/drawer"
    android:layout_width="match_parent"
    android:layout_height="match_parent">

''' + body + '''
<com.google.android.material.navigation.NavigationView
    android:id="@+id/nav_view"
    android:layout_width="wrap_content"
    android:layout_height="match_parent"
    android:layout_gravity="start"
    app:menu="@menu/menu_main" />
</androidx.drawerlayout.widget.DrawerLayout>
''', encoding='utf-8')

K = J/'ui/MainActivity.java'
sub(K, 'toolbar.setOnMenuItemClickListener(menuItem -> {', '''androidx.drawerlayout.widget.DrawerLayout drawer = findViewById(R.id.drawer);
        com.google.android.material.navigation.NavigationView nav = findViewById(R.id.nav_view);
        toolbar.setNavigationOnClickListener(v -> drawer.openDrawer(androidx.core.view.GravityCompat.START));
        androidx.activity.OnBackPressedCallback back = new androidx.activity.OnBackPressedCallback(false) {
            @Override
            public void handleOnBackPressed() {
                drawer.closeDrawers();
            }
        };
        getOnBackPressedDispatcher().addCallback(this, back);
        drawer.addDrawerListener(new androidx.drawerlayout.widget.DrawerLayout.SimpleDrawerListener() {
            @Override
            public void onDrawerOpened(android.view.View view) {
                back.setEnabled(true);
            }
            @Override
            public void onDrawerClosed(android.view.View view) {
                back.setEnabled(false);
            }
        });
        nav.setNavigationItemSelectedListener(menuItem -> {
            drawer.closeDrawers();''')

# Iconos en las categorías de ajustes
V = J/'settings/viewholder/SubmenuViewHolder.java'
sub(V, 'mTextSettingName.setText(item.getNameId());', '''mTextSettingName.setText(item.getNameId());
        int icon;
        switch (mItem.getMenuKey()) {
            case SYSTEM: icon = R.drawable.ic_memory; break;
            case INPUT: icon = R.drawable.ic_controller; break;
            case GRAPHICS: icon = R.drawable.ic_extension; break;
            case LAYOUT: icon = R.drawable.ic_workspaces; break;
            case AUDIO: icon = R.drawable.ic_message; break;
            case CAMERA: icon = R.drawable.ic_deployed; break;
            default: icon = R.drawable.ic_home; break;
        }
        mTextSettingName.setCompoundDrawablesRelativeWithIntrinsicBounds(icon, 0, 0, 0);
        mTextSettingName.setCompoundDrawablePadding(32);
        mTextSettingName.setCompoundDrawableTintList(android.content.res.ColorStateList.valueOf(
                com.google.android.material.color.MaterialColors.getColor(
                        mTextSettingName, com.google.android.material.R.attr.colorPrimary)));''')

# Nombre
sub(M/'AndroidManifest.xml', 'android:label="Citra"', 'android:label="Citra MMJ You"')
print('Cambios aplicados')

# Arreglos de compilación
(R/'xml/shortcuts.xml').write_text('<shortcuts xmlns:android="http://schemas.android.com/apk/res/android"/>')
sub(pathlib.Path('src/common/CMakeLists.txt'), 'if ($ENV{CI})', 'if (FALSE)')
E = pathlib.Path('externals/CMakeLists.txt')
sub(E, 'add_subdirectory(soundtouch)', 'set(INTEGER_SAMPLES ON CACHE BOOL "" FORCE)\nadd_subdirectory(soundtouch)\ntarget_compile_definitions(SoundTouch PUBLIC SOUNDTOUCH_INTEGER_SAMPLES=1)')
sub(E, 'target_include_directories(SoundTouch INTERFACE ./soundtouch/include)', 'target_include_directories(SoundTouch INTERFACE $<BUILD_INTERFACE:${CMAKE_CURRENT_SOURCE_DIR}/soundtouch/include>)')
