package calino.malinov.ski.perso

// Personnalisation de Matthieu (ajoutée au moment de la compilation par
// perso/customize.py) : remplace Modifier.border() dans toute l'appli.
// Les bordures discrètes / décoratives (couleur à moins de 50 % d'opacité)
// ne sont plus dessinées ; les contours francs (ronds des tâches, sélection,
// choix de couleur…) restent.

import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.border as composeBorder
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.RectangleShape
import androidx.compose.ui.graphics.Shape
import androidx.compose.ui.graphics.SolidColor
import androidx.compose.ui.unit.Dp

private const val MIN_VISIBLE_ALPHA = 0.5f

fun Modifier.border(width: Dp, color: Color, shape: Shape = RectangleShape): Modifier =
    if (color.alpha < MIN_VISIBLE_ALPHA) this else this.composeBorder(width, color, shape)

fun Modifier.border(border: BorderStroke, shape: Shape = RectangleShape): Modifier {
    val brush = border.brush
    if (brush is SolidColor && brush.value.alpha < MIN_VISIBLE_ALPHA) return this
    return this.composeBorder(border, shape)
}

fun Modifier.border(width: Dp, brush: Brush, shape: Shape): Modifier =
    if (brush is SolidColor && brush.value.alpha < MIN_VISIBLE_ALPHA) this
    else this.composeBorder(width, brush, shape)
