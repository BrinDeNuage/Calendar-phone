#!/usr/bin/env python3
"""Personnalisations de Matthieu, appliquées au moment de la compilation.

Le code du fork reste identique à l'original (donc « Sync fork » ne crée
jamais de conflit). Ce script modifie la copie de travail juste avant la
compilation, et s'arrête avec une erreur claire si quelque chose n'est plus
à sa place après une mise à jour de Calino.
"""
import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PERSO = ROOT / "perso"
MAIN = ROOT / "app" / "src" / "main"

# ── Tes couleurs pour le thème sombre (« Dark ») ─────────────────────────────
# Clé = nom dans CalinoThemes.PaperDark, valeur = code Kotlin de la couleur.
DARK = {
    "Canvas": "Color(0xFF202020)",          # fond de page
    "Panel": "Color(0xFF28292B)",           # tuiles
    "Side": "Color(0xFF28292B)",            # barre latérale
    "Ink": "Color(0xFFDDDDDD)",             # texte principal
    "Ink2": "Color(0xFFB4B4B4)",            # texte secondaire
    "Ink3": "Color(0xFF8C8C8C)",            # texte discret
    "Accent": "Color(0xFF7DBC25)",          # vert des boutons
    "AccentSoft": "Color(0xFF424141)",      # fonds doux : gris, pas de vert sombre
    "OnAccent": "Color(0xFFFFFFFF)",        # texte blanc sur le vert
    "OnInk": "Color(0xFF202020)",
    "FloatFill": "Color(0xFF28292B)",       # fenêtres / menus flottants
    "OnFloat": "Color(0xFFDDDDDD)",
    "FloatBorder": "Color.Transparent",
    "SurfaceBorder": "Color.Transparent",   # pas de bordures autour des tuiles
    "SelectionFill": "Color(0xFF424141)",   # élément sélectionné : gris
    "OnSelection": "Color(0xFFFFFFFF)",
    "SelectionBorder": "Color.Transparent",
    "Rose": "Color(0xFFC9483E)",            # rouge
    "Blue": "Color(0xFF415DF0)",
    "Green": "Color(0xFF258723)",
    "Amber": "Color(0xFFF78400)",
    "Plum": "Color(0xFF9941B2)",
    "eventTintScale": "20f",                # événements en couleur pleine (1.6f à l'origine)
}

APP_NAME = "Calendar"
LAUNCHER_BACKGROUND = "#202020"


def fail(msg: str) -> None:
    print(f"::error::Personnalisation impossible : {msg}")
    sys.exit(1)


def patch_theme() -> None:
    path = MAIN / "java/calino/malinov/ski/design/CalinoTheme.kt"
    text = path.read_text(encoding="utf-8")
    m = re.search(r"val PaperDark = CalinoPalette\((.*?)\n    \)", text, re.S)
    if not m:
        fail("bloc « val PaperDark = CalinoPalette( » introuvable dans CalinoTheme.kt")
    block = m.group(1)
    for key, value in DARK.items():
        pattern = rf"(\n\s+{key} = )[^\n]*?(,\n)"
        block, n = re.subn(pattern, rf"\g<1>{value}\g<2>", block, count=1)
        if n != 1:
            fail(f"couleur « {key} » introuvable dans PaperDark (CalinoTheme.kt)")
    path.write_text(text[: m.start(1)] + block + text[m.end(1):], encoding="utf-8")
    print("✓ Thème sombre : tes couleurs")


def replace_font() -> None:
    target = MAIN / "res/font/newsreader.ttf"
    if not target.exists():
        fail("res/font/newsreader.ttf introuvable")
    shutil.copyfile(PERSO / "Poppins-SemiBold.ttf", target)
    print("✓ Police des titres : Poppins SemiBold")


def rename_app() -> None:
    path = MAIN / "res/values/strings.xml"
    text = path.read_text(encoding="utf-8")
    new, n = re.subn(r'(<string name="app_name"[^>]*>)[^<]*(</string>)', rf"\g<1>{APP_NAME}\g<2>", text)
    if n != 1:
        fail("app_name introuvable dans res/values/strings.xml")
    path.write_text(new, encoding="utf-8")
    print(f"✓ Nom de l'appli : {APP_NAME}")


def replace_icon() -> None:
    target = MAIN / "res/drawable-nodpi/ic_launcher_foreground.png"
    if not target.exists():
        fail("res/drawable-nodpi/ic_launcher_foreground.png introuvable")
    shutil.copyfile(PERSO / "ic_launcher_foreground.png", target)
    path = MAIN / "res/values/colors.xml"
    text = path.read_text(encoding="utf-8")
    new, n = re.subn(r'(<color name="launcher_background">)[^<]*(</color>)', rf"\g<1>{LAUNCHER_BACKGROUND}\g<2>", text)
    if n != 1:
        fail("launcher_background introuvable dans res/values/colors.xml")
    path.write_text(new, encoding="utf-8")
    print("✓ Icône : ton logo")


def rename_agenda() -> None:
    """« Agenda » → « List » (non bloquant si le texte a changé)."""
    edits = [
        (MAIN / "java/calino/malinov/ski/util/CalinoDisplayOptions.kt", 'Agenda("Agenda", null)', 'Agenda("List", null)'),
        (MAIN / "java/calino/malinov/ski/ui/components/CalinoComponents.kt", 'if (direction == 1) "Agenda" else', 'if (direction == 1) "List" else'),
    ]
    for path, old, new in edits:
        text = path.read_text(encoding="utf-8") if path.exists() else ""
        if old in text:
            path.write_text(text.replace(old, new), encoding="utf-8")
        else:
            print(f"::warning::« Agenda » non trouvé dans {path.name} (ignoré)")
    print("✓ « Agenda » renommé en « List »")


def remove_borders() -> None:
    """Remplace Modifier.border() par la version perso (bordures discrètes masquées)."""
    src = MAIN / "java/calino/malinov/ski"
    target_dir = src / "perso"
    target_dir.mkdir(exist_ok=True)
    shutil.copyfile(PERSO / "PersoBorder.kt", target_dir / "PersoBorder.kt")
    old = "import androidx.compose.foundation.border\n"
    new = "import calino.malinov.ski.perso.border\n"
    count = 0
    for kt in src.rglob("*.kt"):
        if kt.parent == target_dir:
            continue
        text = kt.read_text(encoding="utf-8")
        if old in text:
            kt.write_text(text.replace(old, new), encoding="utf-8")
            count += 1
    if count == 0:
        fail("aucun « import androidx.compose.foundation.border » trouvé")
    print(f"✓ Bordures discrètes masquées ({count} fichiers)")


if __name__ == "__main__":
    patch_theme()
    replace_font()
    rename_app()
    replace_icon()
    rename_agenda()
    remove_borders()
