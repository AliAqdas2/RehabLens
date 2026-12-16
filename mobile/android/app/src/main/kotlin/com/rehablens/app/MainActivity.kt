package com.rehablens.app

import android.content.Intent
import android.graphics.Color
import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.SystemBarStyle
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge
import androidx.annotation.StringRes
import androidx.compose.animation.EnterTransition
import androidx.compose.animation.ExitTransition
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.fillMaxSize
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
import androidx.navigation.compose.currentBackStackEntryAsState
import androidx.navigation.compose.rememberNavController
import com.rehablens.app.data.AppContainer
import com.rehablens.app.design.BottomTabs
import com.rehablens.app.design.RehabTheme
import com.rehablens.app.design.Tab
import com.rehablens.app.live.LiveSessionActivity
import com.rehablens.app.today.Title
import com.rehablens.app.today.TodayScreen
import com.rehablens.app.today.TodayViewModel

/** The four tabs. The camera and the models only run in [LiveSessionActivity]. */
class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        val bars = SystemBarStyle.light(Color.TRANSPARENT, Color.TRANSPARENT)
        enableEdgeToEdge(bars, bars)
        val container = (application as RehabLensApp).container
        setContent {
            RehabTheme {
                Tabs(container, onStart = { startActivity(Intent(this, LiveSessionActivity::class.java)) })
            }
        }
    }
}

@Composable
private fun Tabs(container: AppContainer, onStart: () -> Unit) {
    val nav = rememberNavController()
    val entry by nav.currentBackStackEntryAsState()
    val selected = Tab.entries.find { it.name == entry?.destination?.route } ?: Tab.TODAY
    Column(Modifier.fillMaxSize().background(RehabTheme.colors.background)) {
        NavHost(
            nav, startDestination = Tab.TODAY.name, modifier = Modifier.weight(1f).statusBarsPadding(),
            enterTransition = { EnterTransition.None }, exitTransition = { ExitTransition.None },
        ) {
            composable(Tab.TODAY.name) {
                val vm = viewModel<TodayViewModel>(
                    factory = viewModelFactory { initializer { TodayViewModel(container) } },
                )
                val state by vm.state.collectAsStateWithLifecycle()
                LifecycleEventEffect(Lifecycle.Event.ON_RESUME) { vm.onResume() }
                TodayScreen(state, onStart)
            }
            composable(Tab.EXERCISES.name) { NotReady(Tab.EXERCISES, R.string.exercises_soon) } // step 4
            composable(Tab.PROGRESS.name) { NotReady(Tab.PROGRESS, R.string.progress_soon) } // step 9
            composable(Tab.CARE_TEAM.name) { NotReady(Tab.CARE_TEAM, R.string.care_team_soon) } // step 10
        }
        BottomTabs(selected, onSelect = { tab ->
            nav.navigate(tab.name) {
                // Today always stays at the bottom, so Back leads there from any other tab.
                popUpTo(nav.graph.findStartDestination().id) { saveState = true }
                launchSingleTop = true
                restoreState = true
            }
        })
    }
}

@Composable
private fun NotReady(tab: Tab, @StringRes text: Int) {
    Column(Modifier.fillMaxSize().padding(horizontal = 24.dp, vertical = 16.dp)) {
        Title(stringResource(tab.label))
        Text(stringResource(text), style = RehabTheme.type.body)
    }
}
