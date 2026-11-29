from pathlib import Path

root = Path.cwd()
build_file = root / "build.gradle"
build = build_file.read_text(encoding="utf-8")
coordinate = "curse.maven:rusted-modern-1659007:8686420"

if coordinate not in build:
    build += r'''

// Full port of Rusted Modern 1.2.2 for Minecraft 1.21.1 / NeoForge.
// The exact published JAR is unpacked into Corrosion's output. It is a
// packaging-only dependency: users install the combined Corrosion JAR.
repositories {
    maven { url = uri("https://www.cursemaven.com") }
}

configurations {
    rustedPort
}

dependencies {
    rustedPort("curse.maven:rusted-modern-1659007:8686420")
}

tasks.register("mergeRustedPortTags") {
    doLast {
        def rustedJar = configurations.rustedPort.singleFile
        def rustedTagPath = "data/minecraft/tags/block/mineable/pickaxe.json"
        def rustedTagFile = zipTree(rustedJar).matching { include(rustedTagPath) }.singleFile
        def destination = file("main/resources/" + rustedTagPath)
        def parser = new groovy.json.JsonSlurper()
        def existingTag = parser.parse(destination)
        def rustedTag = parser.parse(rustedTagFile)
        def mergedValues = (existingTag.values + rustedTag.values).unique()
        destination.parentFile.mkdirs()
        destination.text = groovy.json.JsonOutput.prettyPrint(
            groovy.json.JsonOutput.toJson([
                replace: existingTag.containsKey("replace") ? existingTag.replace : false,
                values: mergedValues
            ])
        ) + "\n"
    }
}

tasks.named("processResources").configure {
    dependsOn("mergeRustedPortTags")
}

tasks.named("jar", Jar).configure {
    from({
        configurations.rustedPort.collect { rustedDependency ->
            zipTree(rustedDependency).matching {
                // Gradle emits directory entries from the merged file set.
                exclude { details -> details.isDirectory() }
                // Consolidate the mod metadata below and merge the one shared tag.
                exclude("META-INF/neoforge.mods.toml")
                exclude("META-INF/MANIFEST.MF")
                exclude("data/minecraft/tags/block/mineable/pickaxe.json")
            }
        }
    })
    duplicatesStrategy = DuplicatesStrategy.FAIL
}
'''
    build_file.write_text(build, encoding="utf-8")

toml_file = root / "main/resources/META-INF/neoforge.mods.toml"
toml = toml_file.read_text(encoding="utf-8")
if 'issueTrackerURL=' not in toml:
    toml = toml.replace('loaderVersion="[1,)"\\n', 'loaderVersion="[1,)"\\nissueTrackerURL="https://github.com/ripiters/Rusted/issues/"\\n', 1)
if 'modId="rusted"' not in toml:
    toml += r'''

# Bundled Rusted Modern 1.2.2. Its mod id and registry namespace are retained.
[[mods]]
modId="rusted"
version="1.2.2+mc1.21.1-neoforge"
displayName="Rusted"
authors="ripiters"
description=''' + "'''Rusted causes iron blocks to rust over time.'''" + r'''
displayURL="https://github.com/ripiters/Rusted/"
logoFile="icon.png"

[[mixins]]
config="rusted.mixins.json"

[[dependencies.rusted]]
modId="neoforge"
type="required"
versionRange="[21.1.211,)"
ordering="NONE"
side="BOTH"

[[dependencies.rusted]]
modId="minecraft"
type="required"
versionRange="[1.21.1,)"
ordering="NONE"
side="BOTH"

[[dependencies.rusted]]
modId="create"
type="optional"
versionRange="[6.0.8,)"
ordering="NONE"
side="BOTH"

[[dependencies.rusted]]
modId="sodium"
type="optional"
versionRange="[0.6.9,)"
ordering="NONE"
side="CLIENT"
'''
    toml_file.write_text(toml, encoding="utf-8")

licenses = root / "main/resources/LICENSES"
licenses.mkdir(parents=True, exist_ok=True)
(licenses / "Rusted-MIT.txt").write_text("""MIT License

Copyright (c) 2026 ripiters

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
""", encoding="utf-8")

(licenses / "Rusted-Iron-Textures-MIT.txt").write_text("""MIT License

Copyright 2022 LASER KNIGHTS

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
""", encoding="utf-8")

(licenses / "Rusted-Credits.md").write_text("""# Bundled third-party content

## Rusted Modern 1.2.2+mc1.21.1-neoforge

- Code and logic: ripiters.
- Source: https://github.com/ripiters/Rusted
- License: MIT; full notice: Rusted-MIT.txt.
- The complete published NeoForge JAR is included. Its rusted mod ID,
  Java packages, registry identifiers, assets, recipes, data tags, datapack,
  mixin and optional integrations are retained.

## Rusted Iron textures

- Original work: Rusted Iron.
- Original author credited upstream: Lemon.
- Source: https://github.com/Lemonszz/rusty-iron
- Copyright notice: Copyright 2022 LASER KNIGHTS.
- License: MIT; full notice: Rusted-Iron-Textures-MIT.txt.
- Rusted Modern credits its included textures as inspired by or modified
  from this work.
""", encoding="utf-8")

assert 'modId="corrosion"' in toml
assert 'modId="rusted"' in toml
assert 'config="rusted.mixins.json"' in toml
assert coordinate in build
assert "mergeRustedPortTags" in build
print("Full Rusted 1.2.2 port configured: compiled classes, all resources, mod metadata, mixin, tag merge and MIT attribution.")
