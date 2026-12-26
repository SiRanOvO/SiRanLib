# Build, check and recover

[Home](../README.en.md) · [简体中文](tools.md) · [Examples](../examples/README.en.md)

Run these commands from the SDK root with Python 3.11 or later. You can substitute `py -3` for `python3`. The SDK uses the standard library. Generated projects have their own build helpers and can build offline without the game or another source tree.

## Offline checks

~~~powershell
python3 -B -X utf8 build.py
python3 -B -X utf8 examples/build_all.py ../Demos
python3 -B -X utf8 dependencies.py ../Demos/mods
python3 -B -X utf8 diagnose.py --offline --package SiRanLib.zip --package ../Demos/mods/wayfarer_1.0.0.zip --output ../OfflineCheck
~~~

- `build.py` builds the shared runtime. Inside a generated project it builds that mod. Use `--out-dir` to choose the destination. Each package has ten root language objects. The builder checks script encoding before replacing an existing file.
- `dependencies.py` accepts directories and ZIPs. It checks runtime requirements, versions, required APIs, duplicate declarations and external items. Standalone ZIPs without manifests are excluded from the manifest count. Offline checks cannot see in-game enablement.
- `diagnose.py --offline` also checks script IDs, script keys, item keys, buff keys and language files. Repeat `--package` for each ZIP. Choose a new output directory. In `diagnosis.json`, see `issues` for errors. An empty `runs` means the game did not start.

## Check a copy of the Steam public build

On Windows, start the game through Steam once and exit so it creates its options file. The next command runs selected mods. Use trusted ZIPs. The checker looks for Steam libraries automatically. To specify a location, add `--game-dir "Your Steam Library/steamapps/common/Tinkerlands"` or set `TINKERLANDS_DIR`. The temporary copy goes under the report folder by default. Use `--scratch-dir` to select a folder with sufficient space. Keep both locations outside the game and save directories.

~~~powershell
python3 -B -X utf8 diagnose.py --package SiRanLib.zip --package ../Demos/mods/wayfarer_1.0.0.zip --output ../GearCheck --show
python3 -B -X utf8 equipment_native.py ../GearCheck/diagnosis.json --out ../GearCheck/equipment-layout.json
~~~

The first command checks loading, direct asset references, database fields and manifests at the title screen on an inactive desktop. It copies the game files and options, redirects the user folders and cleans the temporary copy on exit. It opens no world. The second command exports a candidate equipment layout from a complete report. If existing native IDs changed, review the adapter and layout, then sync and rebuild affected mods. Updating the runtime alone cannot change data already compiled into a content ZIP.

The human-readable `summary.txt` is in Chinese. In `diagnosis.json`, check `runs[].loaded` and `complete` for actual load results, `absent` for missing direct references and `equipment.changed` for differences from the SDK. Review these lists even after a successful launch. A title-screen check cannot establish gameplay or save compatibility.

Omit `--package` to inspect installed ZIPs. By default reports go under `verification/check-DATE-TIME` and use the last qualifying full check as a baseline. Use `--baseline DIR` for an explicit comparison or `--without filename.zip` to omit one installed ZIP in the copy. Review building ID changes in `comparison.alerts` first. `compare.py BEFORE AFTER` compares performance for the same build and scenario. Memory figures cover the whole process.

## Back up and restore

Exit the game first. The default source is the current Windows user's Tinkerlands folder. Use `create --source DIR` to select your own copy. Replace the example filename on the second line with the actual path printed on the first.

~~~powershell
python3 -B -X utf8 backup.py create
python3 -B -X utf8 backup.py verify backups/Tinkerlands-YYYYMMDD-HHMMSS-ffffff.zip
python3 -B -X utf8 backup.py restore --out ../Recovered
~~~

The backup covers players, worlds and selected settings. Each file is verified. `restore` uses the newest backup in the default directory unless you supply a ZIP. It writes only to a new folder and leaves live saves intact. Check game and mod versions before reusing restored saves. Keep backups and unreviewed logs private.

## Rebuild the distribution from source

~~~powershell
python3 -B -X utf8 -m unittest discover -s tests -p "test_*.py"
python3 -B -X utf8 release.py ../PreviewBuild
~~~

The last command stages `source/`, the runtime, SDK, examples and `SHA256SUMS.txt` from an explicit source list. Choose a new directory. This command only creates local files.
