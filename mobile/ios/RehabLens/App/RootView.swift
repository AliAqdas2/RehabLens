import SwiftUI

/// Top-level tabs, matching the Android app: Today, Exercises, Progress, Care team.
/// Tabs other than Today are placeholders until their screens are ported.
struct RootView: View {
    var body: some View {
        TabView {
            TodayView()
                .tabItem { Label("Today", systemImage: "clock") }
            PlaceholderScreen(title: "Exercises", message: "The exercise list is coming next.")
                .tabItem { Label("Exercises", systemImage: "list.bullet") }
            PlaceholderScreen(title: "Progress", message: "Finished sessions will show here.")
                .tabItem { Label("Progress", systemImage: "chart.line.uptrend.xyaxis") }
            PlaceholderScreen(title: "Care team", message: "Notes from your physiotherapist will show here.")
                .tabItem { Label("Care team", systemImage: "person") }
        }
        .tint(Color(red: 0.06, green: 0.43, blue: 0.36))
    }
}

struct PlaceholderScreen: View {
    let title: String
    let message: String

    var body: some View {
        NavigationStack {
            Text(message)
                .font(.body)
                .foregroundStyle(.secondary)
                .multilineTextAlignment(.center)
                .padding()
                .frame(maxWidth: .infinity, maxHeight: .infinity)
                .navigationTitle(title)
        }
    }
}

#Preview {
    RootView()
}
