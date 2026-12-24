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


def edit(path, pairs, label: str) -> None:
    """Remplace chaque (ancien, nouveau) dans path ; échoue si un texte manque."""
    text = path.read_text(encoding="utf-8")
    for old, new in pairs:
        if old not in text:
            fail(f"{label} : texte introuvable dans {path.name} → {old.strip()[:60]!r}")
        text = text.replace(old, new)
    path.write_text(text, encoding="utf-8")


def no_dark_lightening() -> None:
    """Mode sombre : couleurs d'événements telles quelles (plus d'éclaircissement)."""
    edit(MAIN / "java/calino/malinov/ski/design/CalinoTheme.kt", [(
        "return DarkHues[color.value] ?: lerp(color, Ink, .26f)",
        "return color",
    )], "Couleurs sombres")
    print("✓ Couleurs des tuiles sans éclaircissement")


def widget_tweaks() -> None:
    """Widget agenda : pastille de couleur plus grande, pastilles de texte retirées."""
    widget = MAIN / "java/calino/malinov/ski/widget"
    edit(widget / "CalinoWidgetStyles.kt", [(
        """                    .size(5.wdp)
                    .background(CalinoWidgetColors.record(row.color))
                    .cornerRadius(3.wdp),""",
        """                    .size(10.wdp)
                    .background(CalinoWidgetColors.record(row.color))
                    .cornerRadius(5.wdp),""",
    )], "Pastille du widget")
    edit(widget / "CalinoAgendaWidget.kt", [
        ("                HeaderPills(today, lookAhead)\n", ""),
        ("                    FooterPill(agenda, today, lookAhead)\n", ""),
        # Plus de pastilles au-dessus : la liste remonte (petite marge seulement)
        ("private val ListGap: Dp @Composable get() = PillHeight + PillInset + 2.wdp",
         "private val ListGap: Dp @Composable get() = PillInset"),
    ], "Pastilles du widget")
    print("✓ Widget : grosse pastille, sans « Today / Next 7 days / Open agenda »")


def rename_calino_texts() -> None:
    """« Calino » visible dans le menu et la recherche → « Calendar »."""
    edit(MAIN / "java/calino/malinov/ski/ui/components/NavSidebar.kt", [(
        '                                "Calino",\n',
        f'                                "{APP_NAME}",\n',
    )], "Titre du menu")
    edit(MAIN / "res/values/strings.xml", [
        ('<string name="phone_search_hint">Search Calino</string>',
         f'<string name="phone_search_hint">Search {APP_NAME}</string>'),
        ("open them in Calino,", f"open them in {APP_NAME},"),
    ], "Textes Calino")
    print(f"✓ « Calino » → « {APP_NAME} » (menu, recherche)")


def trim_drawer() -> None:
    """Menu latéral : Year et Tasks masqués ; « Agenda » → « List »."""
    edit(MAIN / "java/calino/malinov/ski/ui/components/NavSidebar.kt", [
        ("        NavItem(routeLabel(PockRoute.Year), PockRoute.Year, pockRouteIcon(PockRoute.Year)),\n", ""),
        ("        NavItem(routeLabel(PockRoute.Tasks), PockRoute.Tasks, pockRouteIcon(PockRoute.Tasks)),\n", ""),
    ], "Menu latéral")
    edit(MAIN / "res/values/strings_calendar.xml", [(
        '<string name="cal_route_agenda">Agenda</string>',
        '<string name="cal_route_agenda">List</string>',
    )], "Libellé Agenda")
    print("✓ Menu latéral : Month / List / Range")


def white_event_text() -> None:
    """Texte sous les titres d'événements en blanc (liste, semaine, détail)."""
    home = MAIN / "java/calino/malinov/ski/ui/home/HomeScreen.kt"
    edit(home, [
        ("Text(metadata, fontSize = 11.sp, lineHeight = 14.sp, color = CalinoColors.Ink2,",
         "Text(metadata, fontSize = 11.sp, lineHeight = 14.sp, color = CalinoColors.Ink,"),
        ("Text(metadata, fontSize = 11.sp, lineHeight = 14.sp, color = colors.Ink2,",
         "Text(metadata, fontSize = 11.sp, lineHeight = 14.sp, color = colors.Ink,"),
        ("""                        fontSize = 8.sp,
                        lineHeight = CompactMetaLine.value.sp,
                        color = colors.Ink2,""",
         """                        fontSize = 8.sp,
                        lineHeight = CompactMetaLine.value.sp,
                        color = colors.Ink,"""),
        ("""                            fontSize = 8.sp,
                            lineHeight = CompactMetaLine.value.sp,
                            color = colors.Ink3,""",
         """                            fontSize = 8.sp,
                            lineHeight = CompactMetaLine.value.sp,
                            color = colors.Ink,"""),
    ], "Texte des événements")
    hero = MAIN / "java/calino/malinov/ski/ui/components/WhenHero.kt"
    text = hero.read_text(encoding="utf-8")
    if "CalinoColors.Ink2" not in text and "CalinoColors.Ink3" not in text:
        fail("Texte du détail : couleurs introuvables dans WhenHero.kt")
    text = text.replace("CalinoColors.Ink2", "CalinoColors.Ink").replace("CalinoColors.Ink3", "CalinoColors.Ink")
    hero.write_text(text, encoding="utf-8")
    print("✓ Texte sous les titres en blanc")


def drawer_cleanup() -> None:
    """Menu latéral : sans « CALENDAR », sans « Upcoming tasks », « Organize » seulement s'il sert."""
    nav = MAIN / "java/calino/malinov/ski/ui/components/NavSidebar.kt"
    edit(nav, [
        ("""                            Text(
                                stringResource(R.string.cal_calendar_caps),
                                style = CalinoTypography.labelSmall.copy(fontSize = 8.sp, letterSpacing = .9.sp, color = CalinoColors.Ink3),
                            )
""", ""),
        ("""                        SidebarUpcomingTasks(
                            tasks = snapshot.tasks,
                            onTaskClick = onTaskClick,
                            onTaskComplete = onTaskComplete,
                            onTaskAction = onTaskAction,
                        )
""", ""),
        ("""                        SidebarSectionDivider()
                        SidebarSectionLabel(stringResource(R.string.cal_organize_group))
                        SidebarNavGroup {
                            mainItems.forEach { item ->
                                NavRow(item, selected = selectedRoute == item.route) {
                                    onRoute(item.route)
                                    onDismiss()
                                }
                            }
                        }
""", """                        if (mainItems.isNotEmpty()) {
                        SidebarSectionDivider()
                        SidebarSectionLabel(stringResource(R.string.cal_organize_group))
                        SidebarNavGroup {
                            mainItems.forEach { item ->
                                NavRow(item, selected = selectedRoute == item.route) {
                                    onRoute(item.route)
                                    onDismiss()
                                }
                            }
                        }
                        }
"""),
    ], "Menu latéral (nettoyage)")
    print("✓ Menu latéral : sans CALENDAR, Upcoming tasks ni Organize vide")


def calendar_eye() -> None:
    """Calendriers du menu : un œil (affiché / masqué) au lieu de la coche colorée."""
    icons = MAIN / "java/calino/malinov/ski/ui/components/CalinoIcons.kt"
    eye = "moveTo(2f, 12f); curveTo(4.5f, 7f, 8f, 5f, 12f, 5f); curveTo(16f, 5f, 19.5f, 7f, 22f, 12f); curveTo(19.5f, 17f, 16f, 19f, 12f, 19f); curveTo(8f, 19f, 4.5f, 17f, 2f, 12f); close(); circle(12f, 12f, 3f)"
    anchor = '    val ChevronLeft: ImageVector by lazy {'
    edit(icons, [(anchor,
        f'    val Eye: ImageVector by lazy {{ icon("eye") {{ {eye} }} }}\n'
        f'    val EyeOff: ImageVector by lazy {{ icon("eye-off") {{ {eye}; moveTo(3f, 3f); lineTo(21f, 21f) }} }}\n'
        + anchor)], "Icône œil")
    nav = MAIN / "java/calino/malinov/ski/ui/components/NavSidebar.kt"
    edit(nav, [("""                    Box(
                        Modifier
                            .size(20.dp)
                            .clip(RoundedCornerShape(6.dp))
                            .background(if (visible) Color(row.calendar.color) else Color.Transparent)
                            .border(1.dp, Color(row.calendar.color), RoundedCornerShape(6.dp)),
                        contentAlignment = Alignment.Center,
                    ) {
                        if (visible) {
                            Icon(CalinoIcons.Check, null, tint = Color.White, modifier = Modifier.size(14.dp))
                        }
                    }
                }
""", """                    Icon(
                        if (visible) CalinoIcons.Eye else CalinoIcons.EyeOff,
                        null,
                        tint = if (visible) Color(0xFFA0A0A0) else Color(0xFF606060),
                        modifier = Modifier.size(20.dp),
                    )
                }
                Box(
                    Modifier
                        .padding(end = 10.dp)
                        .size(9.dp)
                        .clip(CircleShape)
                        .background(Color(row.calendar.color)),
                )
""")], "Œil des calendriers")
    print("✓ Calendriers : œil + pastille de couleur")


def notification_icon() -> None:
    """Petite icône de notification : silhouette blanche du logo (au lieu d'un rond blanc)."""
    target = MAIN / "res/drawable-nodpi"
    target.mkdir(exist_ok=True)
    shutil.copyfile(PERSO / "ic_stat_calendar.png", target / "ic_stat_calendar.png")
    count = 0
    for kt in (MAIN / "java/calino/malinov/ski/notify").glob("*.kt"):
        text = kt.read_text(encoding="utf-8")
        if ".setSmallIcon(R.mipmap.ic_launcher)" in text:
            kt.write_text(text.replace(".setSmallIcon(R.mipmap.ic_launcher)", ".setSmallIcon(R.drawable.ic_stat_calendar)"), encoding="utf-8")
            count += 1
    if count == 0:
        fail("aucun setSmallIcon(R.mipmap.ic_launcher) trouvé")
    print(f"✓ Icône de notification ({count} fichiers)")


def widget_cards_style() -> None:
    """Widget « Cards » : cartes grises arrondies, barre de couleur large, texte blanc (comme la vue List)."""
    widget = MAIN / "java/calino/malinov/ski/widget"
    edit(widget / "CalinoWidgetTheme.kt", [(
        "    val accent = pair(light.Accent, dark.Accent)\n",
        "    val accent = pair(light.Accent, dark.Accent)\n    val panel = pair(light.Panel, dark.Panel)\n",
    )], "Couleur des cartes du widget")
    edit(widget / "CalinoWidgetStyles.kt", [
        ("""                .background(CalinoWidgetColors.recordTint(row.color))
                .cornerRadius(11.wdp)""",
         """                .background(CalinoWidgetColors.panel)
                .cornerRadius(12.wdp)"""),
        ("""                    .width(3.wdp)
                    .height((if (row.location != null) 26.wdp else 16.wdp))
                    .background(CalinoWidgetColors.record(row.color))
                    .cornerRadius(2.wdp),""",
         """                    .width(6.wdp)
                    .height((if (row.location != null) 30.wdp else 20.wdp))
                    .background(CalinoWidgetColors.record(row.color))
                    .cornerRadius(3.wdp),"""),
        ("style = TextStyle(color = CalinoWidgetColors.ink2, fontSize = 10.5.widgetSp),",
         "style = TextStyle(color = CalinoWidgetColors.ink, fontSize = 10.5.widgetSp),"),
        ("color = if (row.isNext) CalinoWidgetColors.accent else if (row.ended) CalinoWidgetColors.ink3 else CalinoWidgetColors.ink2,",
         "color = if (row.isNext) CalinoWidgetColors.accent else if (row.ended) CalinoWidgetColors.ink3 else CalinoWidgetColors.ink,"),
    ], "Widget Cards")
    print("✓ Widget Cards : style de la vue List")


def week_default_view() -> None:
    """« Range » s'appelle « Week » et devient la vue d'ouverture par défaut."""
    opts = MAIN / "java/calino/malinov/ski/util/CalinoDisplayOptions.kt"
    edit(opts, [
        ('    Week("Week", 0f),', '    Week("Week strip", 0f),'),
        ('    Range("Range", null),', '    Range("Week", null),'),
        ("""        val Default = Week

        fun fromName(name: String?): CalinoDefaultView =""", """        val Default = Range

        fun fromName(name: String?): CalinoDefaultView ="""),
    ], "Vue par défaut")
    edit(MAIN / "res/values/strings_calendar.xml", [
        ('<string name="cal_route_range">Range</string>', '<string name="cal_route_range">Week</string>'),
        ('<string name="cal_range_page">Range</string>', '<string name="cal_range_page">Week</string>'),
    ], "Libellé Range")
    print("✓ « Range » → « Week », vue par défaut")


def month_header() -> None:
    """En-tête Month : icône verte au lieu de « today », mois abrégé si besoin, année alignée."""
    comp = MAIN / "java/calino/malinov/ski/ui/components/CalinoComponents.kt"
    edit(comp, [
        ("    todayIcon: ImageVector? = null,\n", "    todayIcon: ImageVector? = CalinoIcons.CalendarToday,\n"),
        ("""    Row(modifier, verticalAlignment = Alignment.Bottom) {
        // The month name yields the space, not the year: a long name may
        // ellipsize, but "2026" must never break across two lines.
        Text(
            month.month.getDisplayName(TextStyle.FULL, locale).replaceFirstChar { it.uppercase(locale) },
            style = CalinoTypography.titleLarge.copy(fontSize = 27.sp, lineHeight = 30.sp),
            maxLines = 1,
            overflow = TextOverflow.Ellipsis,
            modifier = Modifier.weight(1f, fill = false),
        )
        Text(
            month.year.toString(),
            style = CalinoTypography.bodyMedium,
            color = CalinoColors.Ink3,
            maxLines = 1,
            softWrap = false,
            modifier = Modifier.padding(start = 7.dp, bottom = 4.dp),
        )""",
         """    // Perso : mois complet s'il tient, sinon abrégé (« Dec »), et l'année sur la même ligne de base.
    val shortMonth = androidx.compose.runtime.remember(month) { androidx.compose.runtime.mutableStateOf(false) }
    Row(modifier) {
        Text(
            month.month.getDisplayName(if (shortMonth.value) TextStyle.SHORT else TextStyle.FULL, locale).replaceFirstChar { it.uppercase(locale) },
            style = CalinoTypography.titleLarge.copy(fontSize = 27.sp, lineHeight = 30.sp),
            maxLines = 1,
            overflow = TextOverflow.Ellipsis,
            onTextLayout = { if (it.hasVisualOverflow && !shortMonth.value) shortMonth.value = true },
            modifier = Modifier.weight(1f, fill = false).alignByBaseline(),
        )
        Text(
            month.year.toString(),
            style = CalinoTypography.bodyMedium,
            color = CalinoColors.Ink3,
            maxLines = 1,
            softWrap = false,
            modifier = Modifier.padding(start = 7.dp).alignByBaseline(),
        )"""),
    ], "En-tête Month")
    print("✓ En-tête Month : icône Today, mois abrégé, année alignée")


def label_font() -> None:
    """Titres de sections (VIEWS, CALENDAR, LOCATION…) dans la police normale au lieu de la police à chasse fixe."""
    edit(MAIN / "java/calino/malinov/ski/design/CalinoTheme.kt", [
        ("private val Mono = FontFamily.Monospace", "private val Mono = FontFamily.Default"),
    ], "Police des titres")
    print("✓ Titres de sections : police normale")


def countdown_white() -> None:
    """« in 3 hours », « in 2 days » : toujours en blanc."""
    edit(MAIN / "java/calino/malinov/ski/ui/surfaces/SecondarySurfaces.kt", [(
        "color = if (it.soon) CalinoColors.Accent else CalinoColors.Ink3,",
        "color = androidx.compose.ui.graphics.Color.White,",
    )], "Compte à rebours (détail)")
    edit(MAIN / "java/calino/malinov/ski/ui/components/CalinoComponents.kt", [(
        "color = if (countdownSoon) CalinoColors.Accent else CalinoColors.Ink3,",
        "color = androidx.compose.ui.graphics.Color.White,",
    )], "Compte à rebours (liste)")
    print("✓ Compte à rebours en blanc")


def agenda_day_header() -> None:
    """Liste : jour et date en blanc, pastille verte pour aujourd'hui."""
    edit(MAIN / "java/calino/malinov/ski/ui/surfaces/AgendaScreen.kt", [
        ("""        Text(
            weekday,
            color = CalinoColors.Accent,""",
         """        Text(
            weekday,
            color = androidx.compose.ui.graphics.Color.White,"""),
        (".background(if (isToday) CalinoColors.AccentSoft else CalinoColors.Canvas)",
         ".background(if (isToday) CalinoColors.Accent else CalinoColors.Canvas)"),
        ("color = if (isToday) CalinoColors.Accent else CalinoColors.Ink3,\n                fontSize = 12.5.sp,",
         "color = androidx.compose.ui.graphics.Color.White,\n                fontSize = 12.5.sp,"),
    ], "En-têtes de jours de la liste")
    print("✓ Liste : jour et date en blanc, aujourd'hui en vert")


def no_week_tasks() -> None:
    """Vue Week : sans le bouton / la bande « Sometime this week »."""
    edit(MAIN / "java/calino/malinov/ski/ui/range/RangeScreen.kt", [
        ("    val stripShown = shelfLayout.kind == WeekShelfKind.Strip && shelfLayout.hasTasks\n",
         "    val stripShown = shelfLayout.kind == WeekShelfKind.Strip && shelfLayout.hasTasks && PersoShowWeekTasks\n"),
        ("    val badgeShown = shelfLayout.kind == WeekShelfKind.Badge\n",
         "    val badgeShown = shelfLayout.kind == WeekShelfKind.Badge && PersoShowWeekTasks\n"),
    ], "Sometime this week")
    path = MAIN / "java/calino/malinov/ski/ui/range/RangeScreen.kt"
    path.write_text(path.read_text(encoding="utf-8") + "\n\n/** Perso : bouton « Sometime this week » masqué. */\nprivate val PersoShowWeekTasks: Boolean get() = false\n", encoding="utf-8")
    print("✓ Week : sans « Sometime this week »")


def opaque_week_header() -> None:
    """Week : bandeau des jours opaque (plus de transparence) ; plus de trait vert sous la barre du haut."""
    edit(MAIN / "java/calino/malinov/ski/ui/range/RangeScreen.kt", [(
        """            Modifier.fillMaxWidth().onSizeChanged { size ->
                stripHeight = with(density) { size.height.toDp() }
                onStripHeight(stripHeight)
            },""",
        """            Modifier.fillMaxWidth().background(CalinoColors.Canvas).onSizeChanged { size ->
                stripHeight = with(density) { size.height.toDp() }
                onStripHeight(stripHeight)
            },""",
    ), (
        "            Spacer(Modifier.fillMaxWidth().height(1.dp).background(CalinoColors.Line))\n        }\n    }",
        "            Spacer(Modifier.height(6.dp))\n            Spacer(Modifier.fillMaxWidth().height(1.dp).background(CalinoColors.Line))\n        }\n    }",
    )], "Bandeau des jours")
    # Le « verre dépoli » derrière le bandeau devient un fond plein
    edit(MAIN / "java/calino/malinov/ski/ui/home/HomeScreen.kt", [(
        "drawRect(colors.Canvas.copy(alpha = lerp(1f, .74f, laneBlend)))",
        "drawRect(colors.Canvas)",
    )], "Transparence du bandeau")
    edit(MAIN / "java/calino/malinov/ski/ui/components/CalinoComponents.kt", [(
        """        Modifier.fillMaxWidth().height(2.dp).padding(horizontal = 16.dp)
            .background(CalinoColors.Accent.copy(alpha = .22f)),""",
        """        Modifier.fillMaxWidth().height(2.dp).padding(horizontal = 16.dp),""",
    )], "Trait vert de l'en-tête")
    print("✓ Bandeau des jours opaque (+ marge sous les journées entières), sans trait vert")


def calendar_color_on_save() -> None:
    """Nouvel événement (ou tâche) : couleur de son calendrier dès l'enregistrement, au lieu du rose par défaut."""
    edit(MAIN / "java/calino/malinov/ski/data/repository/CalDavRepository.kt", [
        ("input.copy(calendarId = source.calendar.url)",
         "input.copy(calendarId = source.calendar.url, color = source.calendar.color)"),
        ("input.copy(calendarId = destination.calendar.url)",
         "input.copy(calendarId = destination.calendar.url, color = destination.calendar.color)"),
        ("ordered.copy(calendarId = source.calendar.url)",
         "ordered.copy(calendarId = source.calendar.url, color = source.calendar.color)"),
    ], "Couleur des nouveaux événements")
    print("✓ Nouveaux événements : couleur du calendrier")


def contacts_stay_off() -> None:
    """Contacts : l'appli ne réactive plus l'option toute seule quand le serveur contient des contacts."""
    edit(MAIN / "java/calino/malinov/ski/MainActivity.kt", [(
        "        if (detected.contactsEnabled != preferences.contactsEnabled) preferences.setContactsEnabled(detected.contactsEnabled)\n",
        "",
    )], "Option Contacts")
    print("✓ Contacts : reste désactivé si tu le désactives")


def auto_sync() -> None:
    """Appli ouverte : relit le serveur au retour au premier plan, puis chaque minute."""
    edit(MAIN / "java/calino/malinov/ski/MainActivity.kt", [(
        """    override fun onStart() {
        super.onStart()
        CalinoContainer.get(application).setForeground(true)
    }
""",
        """    private var persoAutoSync: kotlinx.coroutines.Job? = null
    private var persoStartedOnce = false

    override fun onStart() {
        super.onStart()
        val container = CalinoContainer.get(application)
        container.setForeground(true)
        // Au tout premier affichage, l'appli lance déjà sa propre synchro.
        val syncNow = persoStartedOnce
        persoStartedOnce = true
        persoAutoSync?.cancel()
        persoAutoSync = container.scope.launch {
            if (syncNow) runCatching { container.syncConnectedAccounts() }
            while (true) {
                delay(60_000L)
                runCatching { container.syncConnectedAccounts() }
            }
        }
    }
""",
    ), (
        """    override fun onStop() {
        CalinoContainer.get(application).setForeground(false)
""",
        """    override fun onStop() {
        persoAutoSync?.cancel()
        CalinoContainer.get(application).setForeground(false)
""",
    )], "Synchro automatique")
    print("✓ Synchro : au retour dans l'appli, puis chaque minute")


def keep_missed_changes() -> None:
    """Synchro coupée en route : ne plus oublier les modifications qui n'ont pas été lues.

    À l'origine, l'appli enregistre « je suis à jour jusqu'ici » dès qu'elle
    demande au serveur où il en est, donc avant de télécharger les évènements.
    Si elle est coupée entre les deux, la modification est ignorée pour toujours.
    Ici, le repère n'avance qu'une fois les évènements enregistrés.
    """
    base = MAIN / "java/calino/malinov/ski/data/caldav"
    edit(base / "CalDavConnectionManager.kt", [(
        "    val enabledById = account.calendars.associate { it.id to it.enabled }\n    val visibleById",
        "    val storedById = account.calendars.associateBy { it.id }\n"
        "    val enabledById = account.calendars.associate { it.id to it.enabled }\n    val visibleById",
    ), (
        """            readOnly = calendar.readOnly,
            ctag = calendar.ctag,
            syncToken = calendar.syncToken,
            visible =""",
        """            readOnly = calendar.readOnly,
            ctag = storedById[calendar.url]?.ctag,
            syncToken = storedById[calendar.url]?.syncToken,
            visible =""",
    ), (
        "        val enabledById = account.addressBooks.associate { it.id to it.enabled }\n",
        "        val storedById = account.addressBooks.associateBy { it.url }\n"
        "        val enabledById = account.addressBooks.associate { it.id to it.enabled }\n",
    ), (
        """                ctag = book.ctag,
                syncToken = book.syncToken,
                enabled =""",
        """                ctag = storedById[book.url]?.ctag,
                syncToken = storedById[book.url]?.syncToken,
                enabled =""",
    )], "Repère de synchro")
    # Nouveau nom de champ : les repères déjà faussés sur le téléphone sont
    # ignorés, donc tout est relu une fois après l'installation.
    edit(base / "CalDavAccountJson.kt", [
        ('"syncToken"', '"persoSyncToken"'),
        # Un repère vide relu depuis le JSON ne doit pas devenir le texte « null ».
        ('book.optString("persoSyncToken").takeIf { it.isNotEmpty() }',
         'book.optString("persoSyncToken").takeUnless { it.isBlank() || it == "null" }'),
        ('book.optString("ctag").takeIf { it.isNotEmpty() }',
         'book.optString("ctag").takeUnless { it.isBlank() || it == "null" }'),
    ], "Relecture complète")
    print("✓ Synchro : plus de modification oubliée (+ relecture complète après l'installation)")


if __name__ == "__main__":
    patch_theme()
    replace_font()
    rename_app()
    replace_icon()
    rename_agenda()
    remove_borders()
    no_dark_lightening()
    widget_tweaks()
    rename_calino_texts()
    trim_drawer()
    white_event_text()
    drawer_cleanup()
    calendar_eye()
    notification_icon()
    widget_cards_style()
    week_default_view()
    month_header()
    label_font()
    countdown_white()
    agenda_day_header()
    no_week_tasks()
    opaque_week_header()
    calendar_color_on_save()
    contacts_stay_off()
    auto_sync()
    keep_missed_changes()
