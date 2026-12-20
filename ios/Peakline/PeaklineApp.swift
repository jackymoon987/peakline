import SwiftUI
import AVFoundation

@main
struct PeaklineApp: App {
    init() {
        // Game audio respects the silent switch and mixes with music from other apps.
        try? AVAudioSession.sharedInstance().setCategory(.ambient)
        try? AVAudioSession.sharedInstance().setActive(true)
    }

    var body: some Scene {
        WindowGroup {
            GameView()
                .ignoresSafeArea()
                .background(Color.black)
                .statusBarHidden(true)
                .persistentSystemOverlays(.hidden)   // hide the home indicator
                .defersSystemGestures(on: .all)      // edge swipes go to the game first
        }
    }
}
