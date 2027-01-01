import org.kde.plasma.clock

// Plasma's clock, the same one the lock screen uses: calls timeChanged() every full minute
// and as soon as the system time jumps, like when waking up. It's in its own file because, if
// this module ever goes away, we only lose the heads-up and not the whole scene.
Clock {}
