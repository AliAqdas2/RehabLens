package com.rehablens.app

import android.content.Intent
import android.graphics.Color
import android.net.Uri
import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.SystemBarStyle
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge
import androidx.annotation.StringRes
import androidx.compose.animation.EnterTransition
import androidx.compose.animation.ExitTransition
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.navigationBarsPadding
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.statusBarsPadding
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.unit.dp
import androidx.lifecycle.Lifecycle
import androidx.lifecycle.compose.LifecycleEventEffect
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import androidx.lifecycle.viewmodel.compose.viewModel
import androidx.lifecycle.viewmodel.initializer
import androidx.lifecycle.viewmodel.viewModelFactory
import androidx.navigation.NavGraph.Companion.findStartDestination
import androidx.navigation.compose.NavHost
import androidx.navigation.compose.composable
import androidx.navigation.compose.rememberNavController
import com.rehablens.app.data.AppContainer
import com.rehablens.app.design.BottomTabs
import com.rehablens.app.design.RehabTheme
import com.rehablens.app.design.ScreenTitle
import com.rehablens.app.design.Tab
import com.rehablens.app.exercises.ExerciseScreen
import com.rehablens.app.exercises.ExercisesScreen
import com.rehablens.app.exercises.ExercisesViewModel
import com.rehablens.app.live.LiveSessionActivity
import com.rehablens.app.today.TodayScreen
import com.rehablens.app.today.TodayViewModel

private const val EXERCISE = "exercise"

/** Everything except the live session. The camera and the models only run in [LiveSessionActivity]. */
class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        val bars = SystemBarStyle.light(Color.TRANSPARENT, Color.TRANSPARENT)
        enableEdgeToEdge(bars, bars)
        val container = (application as RehabLensApp).container
        setContent {
            RehabTheme {
                Screens(container, onStart = { exercise ->
                    startActivity(
                        Intent(this, LiveSessionActivity::class.java).putExtra(LiveSessionActivity.EXTRA_EXERCISE, exercise),
                    )
                })
            }
        }
    }
}

@Composable
private fun Screens(container: AppContainer, onStart: (exercise: String?) -> Unit) {
    val nav = rememberNavController()
    val openExercise = { name: String -> nav.navigate("$EXERCISE/${Uri.encode(name)}") { launchSingleTop = true } }
    val openTab = { tab: Tab ->
        nav.navigate(tab.name) {
            // Today always stays at the bottom, so Back leads there from any other tab.
            popUpTo(nav.graph.findStartDestination().id) { saveState = true }
            launchSingleTop = true
            restoreState = true
        }
    }
    NavHost(
        nav, startDestination = Tab.TODAY.name,
        modifier = Modifier.fillMaxSize().background(RehabTheme.colors.background).statusBarsPadding(),
        enterTransition = { EnterTransition.None }, exitTransition = { ExitTransition.None },
    ) {
        // The tabs belong to the four main screens. Outside of them, opening a screen without tabs would
        // resize the list that is being left, and it would forget how far it was scrolled.
        fun tab(tab: Tab, content: @Composable () -> Unit) = composable(tab.name) {
            Column(Modifier.fillMaxSize()) {
                Box(Modifier.weight(1f)) { content() }
                BottomTabs(tab, openTab)
            }
        }
        tab(Tab.TODAY) {
            val vm = viewModel<TodayViewModel>(
                factory = viewModelFactory { initializer { TodayViewModel(container) } },
            )
            val state by vm.state.collectAsStateWithLifecycle()
            LifecycleEventEffect(Lifecycle.Event.ON_RESUME) { vm.onResume() }
            TodayScreen(state, { onStart(null) }, openExercise, onChoose = { openTab(Tab.EXERCISES) })
        }
        tab(Tab.EXERCISES) {
            val state by exercises(container).state.collectAsStateWithLifecycle()
            ExercisesScreen(state, openExercise)
        }
        tab(Tab.PROGRESS) { NotReady(Tab.PROGRESS, R.string.progress_soon) } // step 9
        tab(Tab.CARE_TEAM) { NotReady(Tab.CARE_TEAM, R.string.care_team_soon) } // step 10
        composable("$EXERCISE/{name}") { entry ->
            val state by exercises(container).state.collectAsStateWithLifecycle()
            val name = entry.arguments?.getString("name").orEmpty()
            ExerciseScreen(
                state, name, onBack = { nav.popBackStack() }, onStart = { onStart(name) },
                modifier = Modifier.navigationBarsPadding(),
            )
        }
    }
}

@Composable
private fun exercises(container: AppContainer): ExercisesViewModel =
    viewModel(factory = viewModelFactory { initializer { ExercisesViewModel(container) } })

@Composable
private fun NotReady(tab: Tab, @StringRes text: Int) {
    Column(Modifier.fillMaxSize().padding(horizontal = 24.dp, vertical = 16.dp)) {
        ScreenTitle(stringResource(tab.label))
        Text(stringResource(text), style = RehabTheme.type.body)
    }
}
