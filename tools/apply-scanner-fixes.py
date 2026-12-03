#!/usr/bin/env python3
from pathlib import Path

p = Path("project/app/src/main/java/com/example/domain/scanner/MarketScannerCoordinator.kt")
s = p.read_text()

old = """        scannerJob = scope.launch {
            discoverFullUniverse()
            while (isActive) {
                runDeepSweepCycle()
                // Periodic market universe refresh (new listings / delistings)
                discoverFullUniverse()
                delay(2_000L)
            }
        }"""
new = """        scannerJob = scope.launch {
            discoverFullUniverse()
            // WebSockets must be attached only after discovery has populated the universe.
            refreshWebSockets(latestPrefs.enabledExchanges)
            var nextUniverseRefreshAt = System.currentTimeMillis() + UNIVERSE_REFRESH_INTERVAL_MS
            while (isActive) {
                runDeepSweepCycle()
                // Exchange metadata changes slowly; do not refetch it every scan cycle.
                if (System.currentTimeMillis() >= nextUniverseRefreshAt) {
                    discoverFullUniverse()
                    nextUniverseRefreshAt = System.currentTimeMillis() + UNIVERSE_REFRESH_INTERVAL_MS
                    refreshWebSockets(latestPrefs.enabledExchanges)
                }
                delay(SCAN_CYCLE_PAUSE_MS)
            }
        }"""
assert old in s, "scanner loop source changed; refusing unsafe patch"
s = s.replace(old, new, 1)

old = """    private var rotationOffset = 0
"""
new = """    private var rotationOffset = 0

    private companion object {
        const val UNIVERSE_REFRESH_INTERVAL_MS = 5 * 60 * 1000L
        const val SCAN_CYCLE_PAUSE_MS = 250L
        const val MIN_SCAN_WORKERS = 8
        const val MAX_SCAN_WORKERS = 256
    }
"""
assert old in s, "scanner constants insertion point missing"
s = s.replace(old, new, 1)

old = """        val batchLimit = when (latestPrefs.scannerDepth) {
            ScannerDepth.DEPTH_32 -> 64
            ScannerDepth.DEPTH_64 -> 128
            ScannerDepth.DEPTH_128 -> 192
            ScannerDepth.DEPTH_256 -> 256
            ScannerDepth.AUTO_SMART -> eligible.size.coerceAtMost(256)
        }"""
new = """        val batchLimit = when (latestPrefs.scannerDepth) {
            ScannerDepth.DEPTH_32 -> 32
            ScannerDepth.DEPTH_64 -> 64
            ScannerDepth.DEPTH_128 -> 128
            ScannerDepth.DEPTH_256 -> 256
            ScannerDepth.AUTO_SMART -> eligible.size.coerceAtMost(256)
        }"""
assert old in s, "depth batch mapping changed; refusing unsafe patch"
s = s.replace(old, new, 1)

old = "        val semaphore = Semaphore(effectiveWorkers.coerceIn(8, 64))"
new = """        // Preserve the configured 32/64/128/256 concurrency instead of silently capping at 64.
        val semaphore = Semaphore(effectiveWorkers.coerceIn(MIN_SCAN_WORKERS, MAX_SCAN_WORKERS))"""
assert old in s, "worker semaphore source changed; refusing unsafe patch"
s = s.replace(old, new, 1)

p.write_text(s)
print("Applied scanner depth, worker concurrency, discovery cadence and post-discovery WebSocket fixes.")
