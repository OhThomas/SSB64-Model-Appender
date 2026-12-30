<div align="center">
    
# SSB64 Model Appender
Converts binary model pointers from RAM usage to ROM usage, and/or can append it to another file while updating pointers. <br>

This functionality extends to things like trimming F3DEX2 model files (removing duplicate palettes/textures/vertices), updating main file pointers alongside a character model file, adding part data for additional coloring/palettes/animations, or deleting/adding whatever data you want. <br>

(Especially great if you use [Model2F3DEX-SSB](http://n64vault.com/ssb-tools:model2f3dex-ssb))

This was used to help create [San Antonio Remix v2.0.1](https://github.com/OhThomas/smashremix/releases/tag/Latest)

<a href="https://github.com/OhThomas/smashremix/releases/tag/Latest">
    <img src="dddcowboy.png" alt="Cowboy DDD" style="width:160px; height:auto;">
</a>

<br>

<a href="https://github.com/OhThomas/smashremix/releases/tag/Latest">
    <img src="yoshiboshi.webp" alt="Code Demonstration" style="width:320px; height:auto;">
</a>

## Usage
| Case | Example |
| :------- | :------- |
| Append a RAM model: | `python ssb_binary_model_adder.py -file peppy_cowboy.bin -file_to_add peppy_cowboy_cig.bin`|
| Append a ROM model: | `python ssb_binary_model_adder.py -file peppy_cowboy.bin -file_to_add peppy_cowboy_cig_ROM.bin -no_convert`|
| Edit pointer data in a model file without appending anything (adding 0x8 to every pointer): | `python ssb_binary_model_adder.py -file jigglypuff_microphone.bin -add 0x08 -offset 0x0`|
| Subtract (subtracting 0x8 from every pointer that points past 0x8380): | `python ssb_binary_model_adder.py -file jigglypuff_microphone.bin -subtract 0x08 -offset 0x8380`|
| Delete data (updates pointers accordingly): | `python ssb_binary_model_adder.py -file jigglypuff_microphone.bin -delete 0x00-0x5000`|
| Only update the main character file: | `python ssb_binary_model_main.py -file dedede_cowboy_main.bin -req_file "1552 Dedede Cowboy Character" -add 0x08 -offset 0x0100`|
| Update main character file simultaneously: | `python ssb_binary_model_adder.py -file dedede_cowboy.bin -main_file dedede_cowboy_main.bin -req_file "1552 Dedede Cowboy Character" -add 0x08 -offset 0x8380`|
| Convert a model file with RAM addresses (changes pointers based on new offset 0x7370): | `python ssb_binary_model_converter.py -file peppy_cowboy_hat.bin -offset 0x7370`|
| Append a model to a specific location (0x8380) within a file: | `python ssb_binary_model_adder.py -file peppy_cowboy.bin -file_to_add peppy_cowboy_cig.bin -offset 0x8380`|
| Append a folder of parts to a model: | `python ssb_binary_model_adder.py -file 1557_isaac -folder_to_add folder_of_parts`|
| Change texture palette: | `python ssb_binary_model_adder.py -file 1557_isaac -folder_to_add folder_of_parts -costume DE0000000E000000`|
| Add parts that use original character data (give the RAM offset of that character): | `python ssb_binary_model_adder.py -file 0152_boshi -folder_to_add folder_of_parts -original_character_offset 0x802ede10`|
| Change pointer data that points within a range (can be used to help relocate data elsewhere): | `python ssb_binary_model_adder.py -file 1577.bin -offset 0x50D0-0x96C8 -subtract 0x50D0 -output 1577highpoly.bin`|
| Remove extra data (like duplicate palettes, textures, vertices): | `python ssb_binary_model_remover.py -file 1577.bin -main_file 1576.bin -output 1577trim.bin`|
| List part data information: | `python ssb_binary_model_adder.py -file 1577.bin -main_file 1576.bin -list_parts`|
| Add part data (to add coloring, palettes, and/or images [for texture animations] to a part): | `python ssb_binary_model_adder.py -file 1577.bin -main_file 1576.bin -add_part high-7:palette-FFFFFFFF -output 1577newpart.bin`|
| Add parts with shared data (have multiple parts use the same data): | `python ssb_binary_model_adder.py -file 1577.bin -main_file 1576.bin -add_part high-7-low-7-low-8-2:palette-FFFFFFFF -output 1577newpart.bin`|

## Arguments
| Argument | Description |
| :------- | :------- |
| -file | File we're appending to (pointers here need to be connected).|
| -file_to_add | File we're adding.|
| -folder_to_add | Folder to add.|
| -offset | Hexadecimal location of where we're adding the file in the binary; every pointer pointing past this location will be changed (as a string, ex: '0xA4'). Can be used as a range (ex: '0xA4-0xB4').|
| -add | Adds certain amount from pointers that point past given offset. (as a string, ex: '0x8A')|
| -subtract | Subtracts certain amount from pointers that point past given offset. (as a string, ex: '0x8A')|
| -delete | Deletes data from hexadecimal range while updating pointers, (ex: '0x2000-0x4000')|
| -first_pointer | First pointer to start checking (usually following the first FD command) (as a string, ex: '0xA4').|
| -first_pointer_file_to_add | First pointer in the file we're adding, if -2 then we don't change any pointers (usually following the first FD command) (as a string, ex: '0xA4').|
| -no_convert | Prevents converting the binary file_to_add from a single pointer to a 2 pointer command.|
| -costume | Changes FD1 (palette) command with DE000000 0EXXXXXX to make palette based on costume palette. Enter entire DE command, ex 'DE0000000E000000'.|
| -original_character_offset | Changes pointer data to the appropriate location if parts you are adding use vertices/animations/textures/palettes/etc from the original character. Give the characters offset as a string, ex '0x802ede10'.|
| -main_file | Updates pointers in this main file that use this character file.|
| -req_file | Specifies which pointers to update in main character file (-main_file) based on the txt req list, ex: '0FFE Dedede Character'. Will use first txt req file with 'Character' in the name if not set.|
| -no_main | Prevents program from asking to continue without main character file.|
| -no_main_backup | Prevents program from backing up main character file.|
| -keep_extra_palettes | Keeps extra palettes when removing extra data.|
| -keep_extra_textures | Keeps extra textures when removing extra data.|
| -keep_extra_vertices | Keeps extra vertices when removing extra data.|
| -add_part | Adds a part with given types (prim,diff,array,palette) to the part number given (poly-part-index:type-value seperated by commas, ex: 'high-0:palette-FFFFFFFF-array-FFFFFFFF,high-12-0:prim-FF0000FF,low-14-4:prim-FF0000FF-diff-FFFFFF0022222200-array-44444444') (any missing values will be filled with 0, or duplicates of the given string) (part and index in decimal, values in hex) (leaving index blank appends to the end of that part) (you can have parts share data, ex: low-1-high-1-high-2-2:palette-FFFFFFFF).|
| -attribute_offset | Attribute offset for character (if non given, it will find based on first character name in req file for main).|
| -internal_file_resource_offset | Internal file resource offset for character (if non given, it will find based on first character name in req file for main).|
| -list_parts | Prints part data from character file (you must supply main file).|
| -debug | Prints debugging messages to output.|
| -python | Python version or location to run python commands with.|
| -overwrite | Forces overwrite, making output go to -file.|
| -output | Output file.|

## License
Copyright (C) 2025 Thomas Rader

</div>