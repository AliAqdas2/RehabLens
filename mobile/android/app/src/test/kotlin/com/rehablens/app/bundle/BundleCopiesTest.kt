package com.rehablens.app.bundle

import org.junit.Assert.assertEquals
import org.junit.Assert.assertThrows
import org.junit.Rule
import org.junit.Test
import org.junit.rules.TemporaryFolder
import java.io.IOException

class BundleCopiesTest {
    @get:Rule
    val folder = TemporaryFolder()

    private val assets = mutableMapOf("policy.json" to "new policy", "SHA256SUMS" to "sums 1")
    private var copied = mutableListOf<String>()
    private fun refresh(build: String = "1") = refreshCopies(folder.root, build, assets.keys.toList()) {
        copied += it
        assets.getValue(it).byteInputStream()
    }

    private val policy get() = folder.root.resolve("policy.json")

    @Test
    fun oldCopiesAreReplacedOnlyWhenSomethingChanged() {
        policy.writeText("left by an earlier build, which kept no note")
        refresh()
        assertEquals("new policy", policy.readText())

        copied.clear()
        refresh()
        assertEquals(listOf("SHA256SUMS"), copied) // only looked at

        assets += mapOf("policy.json" to "newer policy", "SHA256SUMS" to "sums 2")
        refresh()
        assertEquals("newer policy", policy.readText())

        policy.writeText("touched")
        refresh(build = "2")
        assertEquals("newer policy", policy.readText())

        policy.delete()
        refresh(build = "2")
        assertEquals("newer policy", policy.readText())
    }

    @Test
    fun aCopyThatWasCutOffIsRepeated() {
        refresh()
        assets["policy.json"] = "half"
        assertThrows(IOException::class.java) {
            refreshCopies(folder.root, "2", assets.keys.toList()) {
                if (it == "SHA256SUMS" && policy.readText() == "half") throw IOException("stopped")
                assets.getValue(it).byteInputStream()
            }
        }
        assets["policy.json"] = "whole"
        refresh(build = "1") // the build of the first, complete copy
        assertEquals("whole", policy.readText())
    }
}
