# Arguments for ssb_binary_model_adder.py

# Copyright (C) 2025 Thomas Rader

import argparse

parser = argparse.ArgumentParser()
parser.add_argument("-file","--file",required=True,type=str,help="File we're expanding (pointers here need to be connected).")
parser.add_argument("-file_to_add","--file_to_add","-add_file","--add_file",default="",type=str,help="File to add.")
parser.add_argument("-folder_to_add","--folder_to_add","-add_foler","--add_folder",default="",type=str,help="Folder to add.")
parser.add_argument("-offset","--offset","-location","--location","-range","--range",default="-1",type=str,help="Hexadecimal location of where we're adding the file in the binary (as a string, ex: '0xA4'). Can be range to only change data pointing to said range (ex: '0xA4-0xB4').")
parser.add_argument("-add","--add",default="",type=str,help="Adds certain amount from pointers that point past given offset. (as a string, ex: '0x8A')")
parser.add_argument("-subtract","--subtract",default="",type=str,help="Subtracts certain amount from pointers that point past given offset. (as a string, ex: '0x8A')")
parser.add_argument("-delete","--delete",default="",type=str,help="Deletes data within given offset and updates pointers accordingly. (as a string, ex: '0x00-0x50D0')")
parser.add_argument("-first_pointer","--first_pointer","-internal_file_table_offset","--internal_file_table_offset",default="-1",type=str,help="First pointer to start checking (usually following the first FD command) (as a string, ex: '0xA4').")
parser.add_argument("-first_pointer_file_to_add","--first_pointer_file_to_add","-internal_file_table_offset_fta","--internal_file_table_offset_fta",default="-1",type=str,help="First pointer in the file we're adding, if -2 then we don't change any pointers (usually following the first FD command) (as a string, ex: '0xA4').")
parser.add_argument("-no_convert","--no_convert",action="store_true",help="Prevents converting the binary file_to_add from a single pointer to a 2 pointer command.")
parser.add_argument("-palette_costume","--palette_costume","-costume","--costume",default="",help="Changes FD1 (palette) command with DE000000 0EXXXXXX to make palette based on costume palette. Enter entire DE command, ex DE0000000E000000.")
parser.add_argument("-original_character_offset","--original_character_offset","-original_offset","--original_offset",default="-1",type=str,help="Hexadecimal location of where the original character file started when adding the parts to the RAM (as a string, ex: '0x802EDE10') (set this if you use vertices/palettes/textures/animations from the original character file).")
parser.add_argument("-original_character_file_size","--original_character_file_size",default="-1",type=str,help="File size of original character file. This is used in tandem with original_character_offset to find data locations that are and aren't in the original character file (no need to set this it will set itself).")
parser.add_argument("-main_file","--main_file",default="",type=str,help="Main file of the character (txt req list should be the same name).")
parser.add_argument("-req_file","--req_file",default="",type=str,help="Req file name (name of file in the main txt to identify with) to update pointers in main that are using this file, ex: '0FFE Dedede Character' (if not set it will default to first string in main txt file with 'Character' in it). Only used if -main_file set.")
parser.add_argument("-no_main","--no_main",action="store_true",help="Prevents program asking if you want to continue without main.")
parser.add_argument("-no_main_backup","--no_main_backup",action="store_true",help="Prevent backing up the main file.")
parser.add_argument("-keep_extra_palettes","--keep_extra_palettes",action="store_true",help="Keeps extra palettes when removing extra data.")
parser.add_argument("-keep_extra_textures","--keep_extra_textures",action="store_true",help="Keeps extra textures when removing extra data.")
parser.add_argument("-keep_extra_vertices","--keep_extra_vertices",action="store_true",help="Keeps extra vertices when removing extra data.")
parser.add_argument("-add_part","--add_part",default="",type=str,help="Adds a part with given types (prim,diff,array,palette) to the part number given (poly-part-index:type-value seperated by commas, ex: 'high-0:palette-FFFFFFFF-array-FFFFFFFF,high-12-0:prim-FF0000FF,low-14-4:prim-FF0000FF-diff-FFFFFF0022222200-array-44444444') (any missing values will be filled with 0, or duplicates of the given string) (part and index in decimal, values in hex) (leaving index blank appends to the end of that part) (you can have parts share data, ex: low-1-high-1-high-2-2:palette-FFFFFFFF) (make sure to consider the indexes update as it adds parts, so index appropriately).")
parser.add_argument("-attribute_offset","--attribute_offset",default="",type=str,help="Attribute offset for character (if non given, it will find based on first character name in req file for main).")
parser.add_argument("-internal_file_resource_offset","--internal_file_resource_offset",default="",type=str,help="Internal file resource offset for character (if non given, it will find based on first character name in req file for main).")
parser.add_argument("-list_parts","--list_parts",action="store_true",help="Prints part data from character file (you must supply main file).")
parser.add_argument("-debug","--debug",action="store_true",help="Prints debugging messages to output.")
parser.add_argument("-python","--python","-python_version","--python_version",default="python3",type=str,help="Python version or location to run python commands with.")
parser.add_argument("-overwrite","--overwrite","-force","--force",action="store_true",help="Forces overwrite, making output go to -file.")
parser.add_argument("-o","--o","-output","--output",default="output.bin",type=str,help="Output file.")

args = parser.parse_args()