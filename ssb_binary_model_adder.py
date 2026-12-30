# Adds binary data to a ssb model file while adding offset to all pointers affected.
# Especially useful for models converted for RAM use by Model2F3DEX-SSB.

# TODO: 
#   *   inject pointers properly with last pointer in new data pointing to next possible pointer (or FFFF)
#       right now adding data with offset doesn't work properly when done multiple times.
#   *   fix formatting of this file
#   *   repurpose find_last_pointer_original_character
#   *   delete functions that are now duplicated in ssb_binary_model_functions and make sure it still works
#   *   move args.delete to ssb_binary_model_remover.py

# Copyright (C) 2025 Thomas Rader


import shutil
import os
import subprocess
import binascii
import re
import difflib
import traceback
from inspect import currentframe, getframeinfo
from ssb_binary_model_arguments import args
from ssb_binary_model_main import update_main_pointer_data, req_file_check
from ssb_binary_model_adder_folder import add_files
from ssb_binary_model_functions import remove_hex_from_range, check_for_main, get_first_pointer_original_character, setup_file_paths, get_data, find_pattern, get_last_pointer_info, get_common_parts, target, part_desc_bit_mask, count_costumes, replace_cost_anim, pad_part_color_values, part_type_weighted_list, list_parts, get_part_pointer_append_location, pad_file, add_palette_array_pointers, populate_palette_array_pointer_info, update_fro_file, create_parts_list, create_images_list, animation_split_regex
from ssb_binary_model_characters import *

file_path = args.file
file_to_add_path = args.file_to_add
folder_to_add_path = args.folder_to_add
add = args.add
subtract = args.subtract
hex_location = args.offset
first_pointer = args.first_pointer
first_pointer_fta = args.first_pointer_file_to_add
first_pointer_main = -1 # Create argument
convert = not args.no_convert
debug = args.debug
palette_costume = args.palette_costume
python_version = args.python
overwrite = args.overwrite
output_path = args.o
original_character_offset = args.original_character_offset
original_character_file_size = args.original_character_file_size
num_bytes = 4
offset_to_add = 0
pointers_overwritten = 0
hex_location_range = -1
hex_location_range_section = int("0xFFFF",16)
current_python_file_directory = os.path.dirname(os.path.realpath(__file__))

# Regex expressions
texture_regex = re.compile(r'FD[2-9,A-F][0-8]0000')
palette_regex = re.compile(r'FD[1][0-8]0000')
primitive_regex = re.compile(r'FA000000')
primitive_sync_regex = re.compile(r'E8000000')
rdp_sync_regex = re.compile(r'E7000000')
costume_regex = re.compile(r'DE0000000E[0-9]{6}')

def error_message(e,cf=currentframe()):
    try:
        tb_frame = traceback.extract_tb(e.__traceback__)[-1]
        line_no = tb_frame.lineno
    except Exception as tb_frame_e:
        line_no = cf.f_lineno
    print(f'File "{os.path.basename(getframeinfo(cf).filename)}", line {line_no}, caught at line {cf.f_lineno}, An error occurred: \n{e}\n')

def search_for_main(file_path):
    """
    Finds possible main character files in the same directory of the file
    we're modifying to use if non given.

    Args:
        file_path (str): Source file.

    Returns:
        list of str: All possible main character file candidates found.
    """
    # Setting variables
    main_candidates = []
    dir_path = os.path.dirname(file_path) or os.getcwd()
    main_reg = re.compile(r'.*main.*')
    number_file_candidate = 0

    # Check if file we're modifying is just numbers to see if a number file candidate exists
    base_name = os.path.splitext(os.path.basename(file_path))[0]
    if base_name.isdigit():
        number_file_candidate = int(base_name) - 1

    for files in os.listdir(dir_path):
        if os.path.isfile(os.path.join(dir_path, files)):
            if files.endswith(".txt"):
                continue
            # Checking any file that has main in the name
            if main_reg.match(files):
                main_candidates.append(os.path.join(dir_path, files))
            # If current file we're modifying has all digit name (1234.bin) then we check for file with 1 less (1233.bin)
            if number_file_candidate != 0:
                file_name_digits = os.path.splitext(os.path.basename(files))[0]
                if file_name_digits.isdigit():
                    if int(file_name_digits) == number_file_candidate:
                        main_candidates.append(os.path.join(dir_path, files))

    return main_candidates

# Reads hexadecimal data from a file with hex offset given
def read_hex_from_offset(file_path, offset, num_bytes):
    """
    Reads data from binary file.

    Args:
        file_path (str): Source file.
        offset (str): Where in the file to read the data from.
        num_bytes (int): How many bytes to read.

    Returns:
        str: Hexadecimal data read from binary file.
    """
    try:
        with open(file_path, "rb") as f:
            offset_decimal = int(offset, 16)
            f.seek(offset_decimal)
            data = f.read(num_bytes)
            #print(f"Data read at {offset}: {data.hex()}")
            return data.hex()
    except FileNotFoundError:
        error_message(f"Error: File not found at {file_path}")
    except ValueError:
        error_message(f"Error: Invalid hex location '{offset}'")
    return None

# Writes hexadecimal data to a file with hex offset given
def write_hex_from_offset(new_file_path, offset, hex_string):
    """
    Writes over data in binary file.

    Args:
        new_file_path (str): File to write to.
        offset (str): Where to write the data to.
        hex_string (str): Hexadecimal data we are writing.

    Returns:
        None
    """
    try:
        with open(new_file_path, "rb+") as f:
            offset_decimal = int(offset, 16)
            f.seek(offset_decimal)
            binary_data = binascii.unhexlify(hex_string)
            f.write(binary_data)
            #print(f"Data written at {offset}: {hex_string} as {binary_data}")
    except FileNotFoundError:
        error_message(f"Error: File not found at {new_file_path}")
    except ValueError:
        error_message(f"Error: Invalid hex location '{offset}'")
    except binascii.Error as e:
        error_message(f"Error converting hex string: {e}. Ensure the hex string has an even number of characters and contains only valid hex digits (0-9, A-F).")

# Appends hexadecimal data to a file with hex offset given
def append_hex_from_offset(new_file_path, offset, hex_string):
    """
    Appends data to binary file.

    Args:
        new_file_path (str): File to write to.
        offset (str): Where to append the data to.
        hex_string (str): Hexadecimal data we are appending.

    Returns:
        None
    """
    try:
        with open(new_file_path, "r+b") as f:
            offset_decimal = int(offset, 16)
            f.seek(offset_decimal)
            remaining_data = f.read()
            f.seek(offset_decimal)
            binary_data = hex_string#binascii.unhexlify(hex_string)
            f.write(binary_data)
            f.write(remaining_data)
            #print(f"Data written at {offset}: {hex_string} as {binary_data}")
    except FileNotFoundError:
        error_message(f"Error: File not found at {new_file_path}")
    except ValueError as e:
        error_message(f"Error: Invalid hex location '{offset}' '{e}'")
    except binascii.Error as e:
        error_message(f"Error converting hex string: {e}. Ensure the hex string has an even number of characters and contains only valid hex digits (0-9, A-F).")

def overwrite_file(source_path,destination_path):
    """
    Overwrites destination_path file.

    Args:
        source_path (str): Source file.
        destination_path (str): Output file.

    Returns:
        None
    """
    # Overwriting base file
    if overwrite:
        # Deleting base file
        if os.path.exists(source_path):
            os.remove(source_path)

        # Copying temp to base
        shutil.copy(destination_path, source_path)

        # Deleting temp file
        if os.path.exists(destination_path):
            os.remove(destination_path)
        print(f"Finished modifying {os.path.basename(source_path)}.")
    else:
        print(f"Finished modifying {os.path.basename(destination_path)}.")

# Finds first pointer based on op commands in a f3dex model file
def find_first_pointer(file_path=file_path):
    """
    Finds first pointer location in f3dex model file by looking for op commands. (Finds pointers based on op commands)

    Args:
        file_path (str): Source file.

    Returns:
        int: Location of first pointer; returns -1 if nothing found.
    """
    # Setting variables
    reading_loc = "0x00"
    file_size = int(os.path.getsize(file_path))
    reading_loc_hex = hex(int(reading_loc, 16))
    data = read_hex_from_offset(file_path, reading_loc_hex, 8)
    commands_found = False    # used to look for 01 command

    # Determining index values
    while 1:
        # Setting decimal value to make sure we don't read over file size
        reading_loc_dec = int(reading_loc_hex,16)

        # Checking for 01 command when certain regex have been seen
        if commands_found:
            # Checking for 01 command
            if (str(data[:2]).upper() == "01"):
                return hex(int(reading_loc_hex, 16) + 4) # adding 4 because reading_loc_hex is at the 01 command
        # FD5 = texture
        if (texture_regex.match(str(data[:8]).upper())):
            return hex(int(reading_loc_hex, 16) + 4) # adding 4 because reading_loc_hex is at the FD command
        # FD1 = palette
        elif (palette_regex.match(str(data[:8]).upper())):
            return hex(int(reading_loc_hex, 16) + 4) # adding 4 because reading_loc_hex is at the FD1 command
        # Look for 01 commands if we see these regex; FA = primitive coloring; E8 = tile; E7 = RDP sync
        elif primitive_regex.match(str(data[:8]).upper()) or primitive_sync_regex.match(str(data[:8]).upper()) or rdp_sync_regex.match(str(data[:8]).upper()):
            commands_found = True
        
        # If everything else fails (no index found), then we go through and see if
        # there's an 01 command after an E7 command for our first pointer
        if reading_loc_dec >= file_size:
            error_message("Couldn't find first pointer, exiting.")
            return -1

        # Reading next 8 bytes
        reading_loc = hex(int(reading_loc, 16) + 8)
        reading_loc_hex = hex(int(reading_loc,16))
        data = read_hex_from_offset(file_path, reading_loc_hex, 8)
    return -1

# Returns last pointer based on last DF command in file_path
def find_last_pointer(file_path=file_path):
    """
    Finds last pointer location in f3dex model file based on DF command. (Finds pointers based on op commands)

    Args:
        file_path (str): Source file.

    Returns:
        int: Location of last pointer; returns -1 if nothing found.
    """
    # Setting variables
    file_size = int(os.path.getsize(file_path))
    reading_loc = hex(file_size)
    reading_loc_hex = hex(int(reading_loc, 16))
    data = read_hex_from_offset(file_path, reading_loc_hex, 8)

    while 1:
        # Setting decimal value to make sure we don't read over file size
        reading_loc_dec = int(reading_loc_hex,16)

        # Determining if op commands coming
        if str(data).upper() == "DF00000000000000":
            while 1:
                # Setting decimal value to make sure we don't read over file size
                reading_loc_dec = int(reading_loc_hex,16)

                # Checking for 01 command
                if (str(data[:2]).upper() == "01"):
                    return hex(int(reading_loc_hex, 16) + 4) # adding 4 because reading_loc_hex is at the 01 command

                # No more to read, exiting
                if reading_loc_dec <= 0:
                    print("Couldn't find indexes, exiting.")
                    return -1

                # Reading next 8 bytes
                reading_loc = hex(int(reading_loc, 16) - 8)
                reading_loc_hex = hex(int(reading_loc,16))
                data = read_hex_from_offset(file_path, reading_loc_hex, 8)
        # No more to read, exiting
        if reading_loc_dec <= 0:
            print("Couldn't find indexes, exiting.")
            return -1

        # Reading next 8 bytes
        reading_loc = hex(int(reading_loc, 16) - 8)
        reading_loc_hex = hex(int(reading_loc,16))
        data = read_hex_from_offset(file_path, reading_loc_hex, 8)

# Finds first pointer based on first non zero data in file (used for full pointer conversion on original character file)
def find_first_pointer_original_character(file_path=file_path,reading_loc="0x00",num_bytes=4):
    """
    Finds first pointer location in f3dex model file by looking for first non zero data.

    Args:
        file_path (str): Source file.
        reading_loc (str): Beginning location in hexadecimal, ex: '0x10'.

    Returns:
        int: Location of first pointer; returns -1 if nothing found.
    """
    # Setting variables
    file_size = int(os.path.getsize(file_path))
    reading_loc_hex = hex(int(reading_loc, 16))
    data = read_hex_from_offset(file_path, reading_loc_hex, num_bytes)
    # Determining index values
    while 1:
        # Setting decimal value to make sure we don't read over file size
        reading_loc_dec = int(reading_loc_hex,16)
        
        # Checking for first pointer command
        if (str(data[:4]).upper() != "0000"):
            return hex(int(reading_loc_hex, 16))
        
        # If at the end of the file, exit.
        if reading_loc_dec >= file_size:
            error_message("Couldn't find first pointer in original character file, exiting.")
            return -1
        
        # Reading next 4 bytes
        reading_loc = hex(int(reading_loc, 16) + num_bytes)
        reading_loc_hex = hex(int(reading_loc,16))
        data = read_hex_from_offset(file_path, reading_loc_hex, num_bytes)
    return -1

# Returns last pointer by following first non zero byte which is presumed to be a pointer
def find_last_pointer_original_character(file_path=file_path,ending_loc="0xFFFFFFFF",beginning_loc="0xFFFFFFFF"):
    """
    Finds last pointer location in f3dex model file based on the furthest pointer in the file.
    Will also return first pointer after beginning_loc or last pointer before ending_loc if either set.

    Args:
        file_path (str): Source file.
        ending_loc (str): Returns last pointer before this location if wanted.
        beginning_loc (str): Returns first pointer past this location if wanted.

    Returns:
        int: Location of last pointer; returns -1 if nothing found.
    """
    # Setting variables
    pointer_found = find_first_pointer_original_character(file_path)

    if pointer_found == -1:
        error_message("Couldn't find first pointer in original character so last pointer can't be found either, exiting.")
        return -1

    ending_loc = int(ending_loc, 16)
    beginning_loc = int(beginning_loc, 16)
    file_size = int(os.path.getsize(file_path))
    next_location = hex(int(pointer_found, 16))
    data = read_hex_from_offset(file_path, next_location, 4)
    furthest_pointer = 0

    # Determining index values
    while 1:
        # Setting decimal value to make sure we don't read over file size
        reading_loc_dec = int(next_location,16)
        
        # If at the end of the file, exit.
        if reading_loc_dec >= file_size:
            error_message("Couldn't find last pointer in original character file, exiting.")
            return -1

        # If next pointer is past our end location, return this pointer
        if int(data[:4].upper(),16)*4 >= ending_loc:
            return hex(furthest_pointer * 4)
        
        # If current position is past our beginning_loc, return this pointer
        if reading_loc_dec >= beginning_loc:
            return hex(furthest_pointer * 4)
        
        # Seeing if this is the last pointer
        if str(data[:4]).upper() != "FFFF" and int(str(data[:4]).upper(),16) > furthest_pointer:
            furthest_pointer = int(str(data[:4]).upper(),16)

        # If the next pointer is FFFF, return the furthest pointer found
        # this is how we determine the end of pointers
        if str(data[:4]).upper() == "FFFF":
            return hex(furthest_pointer * 4)

        # Finding next pointer location
        next_location = hex(int(str(data[:4]).upper(),16) * 4)
        data = read_hex_from_offset(file_path, next_location, 4)

        # print(f"{next_location}: {data}")
        # Checking for error
        if next_location == "0x0":
            error_message(f"Location {next_location} not right, data = {data}")
            exit(1)
    return -1

def get_attribute_offset(main_file, req_file):
    """
    Returns attribute offset of a character based on req_file given, if none given
    it finds first mention of character in txt file associated with main ala req_file_check.

    Args:
        main_file (str): Main file path.
        req_file (str): Req name of the character for other files to call for.

    Returns:
        str: Attribute offset of current character.
    """
    # Checking main file
    if main_file == "":
        error_message("No attribute offset or main given when adding a part, can't do without. Exiting.")
        exit(1)

    # Getting req file for character name
    # txt_file_path = os.path.splitext(main_file)[0] + ".txt"
    # if not os.path.isfile(txt_file_path):
    #     error_message(f"Text file not found {txt_file_path}.")
    #     exit(1)
    # args.req_file = req_file_check(txt_file_path,args.req_file)

    # Finding closest matching name in attribute_offsets dict
    matches = difflib.get_close_matches(req_file,attribute_offsets.keys(),n=1,cutoff=0.0)
    if not matches:
        error_message(f"No match found for attribute_offsets using {req_file}, exiting.")
        exit(1)

    # Printing debug for attribute_offset match
    if args.debug:
        print(f"match = {matches[0]}, attribute offset = {attribute_offsets.get(matches[0])}")

    return attribute_offsets.get(matches[0])

def check_for_internal_file_resource_offset(source_file, req_file):
    """
    Checks for fro (internal file resource offset) file, if none found it will find the closest matching name
    from internal file resource offset and create a new fro file for the character with it.

    Args:
        source_file (str): File path.
        req_file (str): Req name of the character for other files to call for.

    Returns:
        str: Internal file resource offset for the (in hexadecimal).
    
    TODO:
        - Currently will not warn user if ifro changes during program and it ends up matching what's in 
        an output fro file that already exists. Determine if that's the desired use case.
    """
    # Checking main file
    if source_file == "":
        error_message("No internal file resource offset or character file given when adding a part, can't do without. Exiting.")
        exit(1)

    # Finding closest matching name in internal_file_resource_offset dict
    matches = difflib.get_close_matches(args.req_file,internal_file_resource_offset.keys(),n=1,cutoff=0.0)
    if not matches:
        error_message(f"No match found for attribute_offsets using {args.req_file}, exiting.")
        exit(1)

    # Getting internal file resource offset
    ifro = internal_file_resource_offset.get(matches[0])
    if args.internal_file_resource_offset != "":
        ifro = args.internal_file_resource_offset

    # Checking for fro file
    fro_file_path = os.path.splitext(source_file)[0] + ".fro"
    try:
        if not os.path.isfile(fro_file_path):
            print(f"Creating fro file {fro_file_path} with internal file resource offset of {ifro}.")
            with open(fro_file_path, "w") as file:
                file.write(ifro)
        else:
            with open(fro_file_path, "r") as file:
                ifro = file.readline()
    except Exception as e:
        error_message(e)    

    # Printing debug for internal_file_resource_offset match
    if args.debug:
        print(f"match = {matches[0]}, match internal file resource offset = {internal_file_resource_offset.get(matches[0])}; returning internal file resource offset = {ifro}")

    return ifro

def populate_req_file(main_file):
    """
    Finds req file based on first Character name required in main text file for requirements.

    Args:
        main_file (str): Main file for a character.

    Returns:
        str: Req file name for this character.
    """
    # Getting req file for character name
    txt_file_path = os.path.splitext(main_file)[0] + ".txt"
    if not os.path.isfile(txt_file_path):
        error_message(f"Text file not found {txt_file_path}.")
        exit(1)
    return req_file_check(txt_file_path,args.req_file)

# Checking if original_character_file_size is set
if original_character_offset != "-1" and original_character_file_size == "-1":
    original_character_file_size = str(os.path.getsize(file_path))
    args.original_character_file_size = original_character_file_size

# Checking arguments
if file_to_add_path == "" and folder_to_add_path == "" and subtract == "" and add == "" and args.delete == "" and args.add_part == "" and not args.list_parts:
    error_message(f"Error file_to_add is '{file_to_add_path}' and there's nothing to subtract/add, subtract = '{subtract}', nothing to delete, delete = '{args.delete}', nothing to do, exiting.")
    exit(1)
if add != "" and subtract != "":
    error_message(f"Error, both subtract and add are set, subtract is '{subtract}' and add is '{add}'. You need to choose to either subtract or add, exiting.")
    exit(1)
if palette_costume != "" and not (costume_regex.match(str(palette_costume).upper())):
    error_message(f"Error, palette_costume doesn't match DE000000 0EXXXXXX, exiting.")
    exit(1)

# Checking for main file
args.main_file = check_for_main(file_path,args.main_file,args.no_main)
first_pointer_main = get_first_pointer_original_character(args.main_file,first_pointer_main,args.debug)

# Checking for req name
args.req_file = populate_req_file(args.main_file)

# Folder code redirection
if folder_to_add_path != "":
    # Get the current working directory
    current_directory = os.getcwd()
    source_path = os.path.join(current_directory,args.file)
    destination_path = os.path.join(current_directory,args.o)
    args.internal_file_resource_offset = check_for_internal_file_resource_offset(destination_path,args.req_file)
    args.internal_file_resource_offset = check_for_internal_file_resource_offset(source_path,args.req_file)
    add_files()
    update_fro_file(destination_path,args.internal_file_resource_offset)
    exit(0)

# Setting up / duplicating necessary files
source_path, destination_path, file_to_add_path, file_to_add_path_temp, offset_to_add = setup_file_paths(file_path,output_path,args.main_file,args.no_main_backup,file_to_add_path,add,subtract,args.delete,args.debug,overwrite)

# Checking for internal file resource offset (and checking for destination_path so we can easily see if it changes at the end of the program)
args.internal_file_resource_offset = check_for_internal_file_resource_offset(destination_path,args.req_file)
args.internal_file_resource_offset = check_for_internal_file_resource_offset(source_path,args.req_file)

# Making sure first_pointer is set
first_pointer = get_first_pointer_original_character(file_path,first_pointer,args.debug)

# If first_pointer is still -1 then something went wrong
if first_pointer == -1:
    error_message(f"Error finding first pointer in {file_path}, first_pointer = {first_pointer}")
    exit(1)

# Making sure offset is set
if hex_location == "-1":
    file_size = int(os.path.getsize(file_path))
    hex_location = hex(file_size)
    if debug:
        print(f"Offset set to end of file at {hex_location}")
else:
    # Parsing offset to make sure it's not ranged
    if "-" in hex_location:
        hex_location_range = hex_location.split("-")[1]
        hex_location = hex_location.split("-")[0]
        hex_location_range_section = int(hex_location_range, 16) / 4

# Setting section to see if we need to change other pointers based on where we're adding
hex_location_section = int(hex_location, 16) / 4

# Getting 4 bytes from first pointer
hex_content = read_hex_from_offset(file_path, first_pointer, num_bytes)
current_location = first_pointer

# Getting base offset
# TODO: Look for 01 command after appropriate commands seen
def get_base_offset_ROM(file_path=file_path):
    """
    Gets base offset pointers use in a ROM model file. (Finds pointers based on op commands) 

    Args:
        file_path (str): Source file.

    Returns:
        int: Base offset of pointers.
    """
    
    # Debug printing
    if debug:
        print(f"Getting base offset in {os.path.basename(file_path)}:")
    
    # Setting variables
    reading_loc = "0x00"
    base_offset = "0x00"
    base_offset_dec = 65535 # FFFF
    file_size = int(os.path.getsize(file_path))
    reading_loc_hex = hex(int(reading_loc, 16))
    data = read_hex_from_offset(file_path, reading_loc_hex, 8)

    # Looping through file
    while 1:
        # Setting decimal value for location
        reading_loc_dec = int(reading_loc_hex,16)
        
        # Determining indexes
        # FD5 = texture
        if (texture_regex.match(str(data[:8]).upper())):
            location_offset = int(data[12:16],16)
            # print(f"location offset is {location_offset} hex is {data[12:16]}")
            if location_offset < base_offset_dec:
                base_offset_dec = location_offset
                base_offset = data[12:16]
        # FD1 = palette
        elif (palette_regex.match(str(data[:8]).upper())):
            location_offset = int(data[12:16],16)
            if location_offset < base_offset_dec:
                base_offset_dec = location_offset
                base_offset = data[12:16]
        # FA = primitive coloring
        elif (primitive_regex.match(str(data[:8]).upper())):
            while 1:
                reading_loc_dec = int(reading_loc_hex,16)

                # Checking for 01 command
                if (str(data[:2]).upper() == "01"):
                    # No texture found, set base_offset to where next 01 command points to
                    location_offset = int(data[12:16],16)
                    if location_offset < base_offset_dec:
                        base_offset_dec = location_offset
                        base_offset = data[12:16]
                    break
                # DF = end; only going through first commands
                elif str(data[:8]).upper() == "DF000000":
                    if base_offset_dec != 65535:
                        return base_offset

                # No more to read, exiting
                if reading_loc_dec >= file_size:
                    return base_offset

                # Reading next 8 bytes
                reading_loc = hex(int(reading_loc, 16) + 8)
                reading_loc_hex = hex(int(reading_loc,16))
                data = read_hex_from_offset(file_path, reading_loc_hex, 8)
            # base_offset = data[4:]
        # DF = end; only going through first commands
        elif str(data[:8]).upper() == "DF000000":
            if base_offset_dec != 65535:
                return base_offset
        # No more to read, exiting
        if reading_loc_dec >= file_size:
            return base_offset

        # Reading next 8 bytes
        reading_loc = hex(int(reading_loc, 16) + 8)
        reading_loc_hex = hex(int(reading_loc,16))
        data = read_hex_from_offset(file_path, reading_loc_hex, 8)
    return base_offset

# Updating pointer data
def update_pointer_data(file_path=file_path,destination_path=destination_path,hex_content=hex_content,current_location=current_location,hex_location_section=hex_location_section,offset_to_add=offset_to_add,num_bytes=num_bytes,pointers_overwritten=pointers_overwritten,force_offset=0,hex_location_range_section=65535,internal_file_resource=False):
    """
    Updates pointers in a file for ROM usage based on offset and amount given. (Finds pointers based on previous pointer location) 

    Args:
        file_path (str): Source file.
        destination_path (str): Output that the changes go to.
        hex_content (str): Current hexadecimal value we're at (pointer).
        current_location (str): Where we are in file_path, aka where hex_content is.
        hex_location_section (int): current_location / 4: if a pointer is more than this then we update it.
        offset_to_add (int): Decimal value that will be added to pointers.
        num_bytes (int): How many bytes we read when reading binary data.
        pointers_overwritten (int): Keeps track of how many pointers we've overwritten.
        force_offset(int): Used mainly for the file we're adding to the base file; overrules hex_location_section and always adds whatever value in offset_to_add to every pointer encountered. (also used for adding pointer difference)
        hex_location_range_section (int): If a pointer is less than this then we update it.
        internal_file_resource (bool): If looking for internal file resource pointers set this to True.

    Returns:
        None
    """
    # Setting variables
    if hex_content == -1:
        hex_content = read_hex_from_offset(file_path, current_location, num_bytes)

    # Loop with internal file resource
    if not internal_file_resource:
        update_pointer_data(file_path,destination_path,-1,args.internal_file_resource_offset,hex_location_section,offset_to_add,num_bytes,pointers_overwritten,0,hex_location_range_section,True)

    # Making sure internal file resource offset is set
    if internal_file_resource and (args.internal_file_resource_offset.lower() == "0x3fffc" or int(args.internal_file_resource_offset,16) == 0):
        return

    # Updating internal file resource offset
    if internal_file_resource:
        ifro_int = int(int(args.internal_file_resource_offset,16)/4)
        if ifro_int >= hex_location_section and ifro_int <= hex_location_range_section:
            args.internal_file_resource_offset = hex((ifro_int + offset_to_add) * 4)
    
    # Debug printing
    print(f"Updating pointers in {os.path.basename(file_path)} into output {os.path.basename(destination_path)}:")
    
    while hex_content:
        # Setting upper and lower bits
        hex_content_upper_offset = int(hex_content[:4], 16) # This is what points to the next pointer
        hex_content_lower_offset = int(hex_content[4:], 16) # This is what points to the data
        new_upper_offset = -1
        new_lower_offset = -1
        new_upper_offset_padded = '{:04x}'.format(int(hex_content[:4], 16))
        new_lower_offset_padded = '{:04x}'.format(int(hex_content[4:], 16))

        # Making sure there's another pointer
        if hex_content_upper_offset == 0:
            error_message(f"Error, pointer at {hex_content} not pointing to anything. First 4 bytes are {new_upper_offset_padded}")
            exit(1)

        # If the offset we're adding is before the pointer locations, then we need to change them and add the offset
        if hex_content_upper_offset >= hex_location_section and hex_content_upper_offset <= hex_location_range_section:
            # print(f"Upper hexadecimal content is bigger")
            new_upper_offset = hex_content_upper_offset + offset_to_add
            new_upper_offset_padded = '{:04x}'.format(int(new_upper_offset)) # 0000 byte format
        if hex_content_lower_offset >= hex_location_section and hex_content_lower_offset <= hex_location_range_section:
            # print(f"Lower hexadecimal content is bigger")
            # Don't update if internal file resource
            if not internal_file_resource:
                new_lower_offset = hex_content_lower_offset + offset_to_add
                new_lower_offset_padded = '{:04x}'.format(int(new_lower_offset)) # 0000 byte format

        # Force offset change when using file_to_add (if we're looking at that and not the base file)
        if force_offset != 0:
            new_upper_offset = hex_content_upper_offset + offset_to_add
            new_upper_offset_padded = '{:04x}'.format(int(new_upper_offset)) # 0000 byte format
            new_lower_offset = hex_content_lower_offset + offset_to_add
            new_lower_offset_padded = '{:04x}'.format(int(new_lower_offset)) # 0000 byte format

        
        # If upper bytes are 0xFFFF that indicates end of file so don't add the offset
        if hex_content_upper_offset == 65535:
            new_upper_offset = 65535
            new_upper_offset_padded = '{:04x}'.format(int(new_upper_offset))

        # Making sure new bytes aren't bigger than possible (0xFFFF)
        if new_upper_offset >= 65536 or new_lower_offset >= 65536:
            error_message(f"Error with lower_offset: {new_lower_offset} or upper_offset:{new_upper_offset} being greater than 0xFFFF.")
            exit(1)

        # One or both of the pointers was after our insertion, so we must add the offset and update
        if new_upper_offset != -1 or new_lower_offset != -1:
            # Setting new byte
            new_byte_to_write = new_upper_offset_padded + new_lower_offset_padded

            # Making sure the bytes are different
            if hex_content != new_byte_to_write:
                # Making sure new byte is 4 bytes (less than 0xFFFF FFFF), then writing it to the new file
                if int(new_byte_to_write,16) > 4294967295:
                    print(f"Error, {new_upper_offset_padded} {new_lower_offset_padded} > 0xFFFFFFFF")
                # Changing byte
                else:
                    if args.debug:
                        print(f"{current_location}: changing {hex_content} to {new_byte_to_write}\n")
                    write_hex_from_offset(destination_path,current_location,new_byte_to_write)
                    pointers_overwritten = pointers_overwritten + 1

        # End of file (0xFFFF)
        if hex_content_upper_offset == 65535:
            print(f"Done writing to {os.path.basename(destination_path)}, total pointers overwritten = {pointers_overwritten}\n")
            return None

        # Update our next pointer location if it was changed (only do this if the content is already added)
        #if hex_content_upper_offset >= hex_location_section:
            # hex_content_upper_offset = new_upper_offset

        # Going to next pointer location
        current_location = hex((int(hex_content_upper_offset) * 4) + force_offset)
        hex_content = read_hex_from_offset(file_path, current_location, num_bytes)
    else:
        error_message("Error, couldn't find pointer.")
        exit(1)

# Setting up if we're deleting data
if args.delete:
    try:
        # Seperating our delete range
        beginning_range = args.delete.split("-")[0]
        ending_range = args.delete.split("-")[1]

        # Subtracting difference from all pointers pointing past ending_range
        offset_to_add = ((int(ending_range,16) - int(beginning_range,16)) * -1) / 4
        hex_location_section = int(ending_range,16) / 4

        # Printing ranges debug
        if debug:
            print(f"beginning_range = {beginning_range} ending_range = {ending_range} offset_to_add = {offset_to_add} hex_location_section = {hex_location_section}")

        # Finding first pointer after ending_range to set our last pointer before beginning_range to
        hanging_pointers = find_last_pointer_original_character(destination_path,beginning_loc=ending_range)
        hanging_pointers_data = read_hex_from_offset(destination_path,hanging_pointers,4)

        # Finding last pointer before beginning_range to set to our hanging pointers
        hanging_pointer = find_last_pointer_original_character(destination_path,beginning_range)
        new_pointer_location = hex(int(hanging_pointers,16) - (int(ending_range,16) - int(beginning_range,16)))

        # Updating pointer data
        update_pointer_data(file_path,destination_path,-1,first_pointer,hex_location_section,offset_to_add,num_bytes,pointers_overwritten)
        
        # Updating main character file pointers
        if args.main_file != "":
            update_main_pointer_data(args.main_file,args.main_file,first_pointer_main,hex_location_section,offset_to_add,args.req_file,num_bytes,pointers_overwritten,overwrite=True)

        # Printing pointer debug data
        if debug:
            print(f"hanging_pointers = {hanging_pointers} hanging_pointers_data = {hanging_pointers_data}\nhanging_pointer = {hanging_pointer} new_pointer_location = {"0x"+'{:04x}'.format(int(new_pointer_location,16))}")

        # Redirecting hanging pointer
        write_hex_from_offset(destination_path,hanging_pointer,'{:04x}'.format(int(int(new_pointer_location,16) / 4)))

        # Removing hexadecimal data
        remove_hex_from_range(destination_path,args.delete)

        # Overwriting if set
        overwrite_file(source_path,destination_path)

        # Done deleting data
        exit(0)
    except Exception as e:
        error_message(e)
        exit(1)

def append_part_pointer(source_path,destination_path,main_file,first_pointer_main,first_pointer_character,part_number_loc_beg,part_number_loc,material=False,pointers_str="",part_index=-1,new_data_offset="",pointers_overwritten=0,hex_location_range_section=65535):
    """
    Appends a part pointer to the appropriate spot within a character file while updating pointers.

    Args:
        file_path (str): Source file (character file).
        destination_path (str): Output that the changes go to.
        main_file (str): Main file.
        first_pointer_main (str): First pointer in main file.
        first_pointer_character (str): First pointer in character file.
        part_number_loc_beg (str): Beginning of part pointers (in hexadecimal).
        part_number_loc (str): Where to put the pointer (in hexadecimal).
        material (bool): If set we'll add 4 to part_number_loc.
        pointer_str (str): String of all pointers
        part_index (int): Index of where the part is being appended to (-1 appends at end).
        new_data_offset (str): Where to point the new part pointer (leaving blank will point to end of file where it's assumed it will be written to after this) (in hexadecimal ex: '0x400').
        pointers_overwritten (int): Keeps track of how many pointers we've overwritten.
        hex_location_range_section (int): if a pointer is less than this then we update it.

    Returns:
        None
    """
    # Finding hanging pointers, looking forward or behind depending on if we're appending (to know where pointers for sure are)
    if part_index == -1:
        last_pointer = find_last_pointer_original_character(destination_path,part_number_loc)
        next_pointer = hex((int(read_hex_from_offset(destination_path,last_pointer,2),16) + 1) * 4)
    else:
        last_pointer = find_last_pointer_original_character(destination_path,part_number_loc)
        next_pointer = hex(int(part_number_loc,16) + 4)

    current_pointer = part_number_loc

    # Getting sections for the pointers
    current_pointer_sec = '{:04x}'.format(int(int(current_pointer,16)/4))
    next_pointer_sec = '{:04x}'.format(int(int(next_pointer,16)/4))
    if new_data_offset == "":
        end_of_file_hex_section = '{:04x}'.format(int((os.path.getsize(destination_path) + 4) / 4))
    else:
        end_of_file_hex_section = '{:04x}'.format(int((int(new_data_offset,16) + 4)/4))

    # Setting up location variables to add data
    hex_location_section = int((int(part_number_loc, 16) + 4 ) / 4)
    offset_to_add = 1

    # Debug print for pointer locations
    if args.debug:
        print(f"part_number_loc = {part_number_loc}")
        print(f"next pointer = {next_pointer} last pointer = {last_pointer} current_pointer = {current_pointer}")
        print(f"current_pointer_sec = {current_pointer_sec} next_pointer_sec = {next_pointer_sec}")

    # Updating base file pointers
    update_pointer_data(destination_path,destination_path,-1,first_pointer_character,hex_location_section,offset_to_add,4,pointers_overwritten,0,hex_location_range_section)
    # Updating main character file pointers
    if args.main_file != "":
        update_main_pointer_data(main_file,main_file,first_pointer_main,hex_location_section,offset_to_add,args.req_file,4,pointers_overwritten,0,hex_location_range_section,overwrite=True)

    # Updating hanging pointers
    write_hex_from_offset(destination_path,last_pointer,current_pointer_sec)
    append_hex_from_offset(destination_path,current_pointer,bytes.fromhex(next_pointer_sec+end_of_file_hex_section))

def append_leftover_parts(leftover_parts):
    """
    Adds parts that already have data in the file.

    Args:
        leftover_parts (str): List of part indexes that start with the part index that has the part data, then the rest need to point to that.

    Returns:
        None
    """
    # Going through all leftover parts
    for leftover_iter, leftover in enumerate(leftover_parts):
        # Splitting based on low/high input
        leftover_splits = re.split(r'(?=(?:low|high)-)',leftover)
        left_mat_loc = 0
        left_anim_loc = 0

        # Going through indexes for this single data part
        for leftover_split in leftover_splits:
            if leftover_split == '':
                continue
            try:
                part_poly = leftover_split.split('-')[0]
                part_number = leftover_split.split('-')[1]
                part_index = int(leftover_split.split("-")[2])
            except (IndexError,ValueError) as e:
                part_poly = leftover_split.split("-")[0]
                part_number = int(leftover_split.split("-")[1])
                part_index = -1
            print(f'leftover_split = {leftover_split} leftover_splits = {leftover_splits} leftover_parts = {leftover_parts} part_number = {part_number} part_index = {part_index}')

            # Setting up to get pointer info
            low_poly = (part_poly.lower()[:2] == "lo")
            material_pointers,material_pointers_str,material_data,animation_pointers,animation_pointers_str,animation_data,hp_pointer,lp_pointer = get_common_parts(destination_path,args.main_file,args.attribute_offset,low_poly)
            images = create_images_list(material_pointers_str)

            # Getting pointer info
            left_mat_part_loc = get_part_pointer_append_location(destination_path,int(part_number),part_index,images,material_pointers)
            left_anim_part_loc = get_part_pointer_append_location(destination_path,int(part_number),part_index,images,animation_pointers,False)

            # If we're on the first part in the index (the one that is already in the file and has where to point the data to)
            if left_mat_loc == 0:
                # If we appended this part go back to read it
                if part_index == -1:
                    left_mat_part_loc = hex(int(left_mat_part_loc,16)-4)
                    left_anim_part_loc = hex(int(left_anim_part_loc,16)-4)

                # Reading where the data is to point all the other parts to it
                left_mat_loc = target(read_hex_from_offset(destination_path,left_mat_part_loc,4))
                left_anim_loc = target(read_hex_from_offset(destination_path,left_anim_part_loc,4))
            else:
                # Appending animation pointer part
                append_part_pointer(destination_path,destination_path,args.main_file,first_pointer_main,first_pointer,animation_pointers,left_anim_part_loc,False,animation_pointers_str,part_index,left_anim_loc,pointers_overwritten,hex_location_range_section)

                # Adding 4 to where we think the material data is for what we just appended
                if int(left_anim_part_loc,16) < int(left_mat_loc,16):
                    left_mat_loc = hex(int(left_mat_loc,16)+4)

                # Appending material pointer part
                append_part_pointer(destination_path,destination_path,args.main_file,first_pointer_main,first_pointer,material_pointers,left_mat_part_loc,True,material_pointers_str,part_index,left_mat_loc,pointers_overwritten,hex_location_range_section)
            print(f'leftover_parts = {leftover} part_poly = {part_poly} part_number = {part_number} left_mat_loc = {left_mat_loc} left_anim_loc = {left_anim_loc}')

def pad_pointer_parts(odd_parts_amount,part_number_loc_beg,pointers_str):
    """
    Adds parts that already have data in the file.

    Args:
        odd_parts_amount (str): Odd amount of high or low poly parts (separate lists).
        part_number_loc_beg (str): Beginning of part pointers (in hexadecimal).
        pointers_str (str): Entire part pointers string (in hexadecimal).

    Returns:
        None
    """
    # If there's an odd amount of parts being added, we should add a buffer 00000000 to properly space the file.
    if odd_parts_amount:
        # Updating out data pointer that we just set (not needed because we update below)
        # end_of_file_hex_section = '{:04x}'.format(int((os.path.getsize(destination_path) + 4) / 4))
        # write_hex_from_offset(destination_path,current_pointer,next_pointer_sec+end_of_file_hex_section)

        # Setting up pointers to update
        new_part_pad = int(part_number_loc_beg,16) + 4          # 4 for new part we added
        new_part_pad = new_part_pad + int(len(pointers_str)/2)  # adding part pointer string to go to end
        hex_location_section = int(new_part_pad / 4)            # Changing this for pointers (pointing right before what we're about to append)

        # Debug statement for part padding info
        if args.debug:
            print(f"part_number_loc_beg = {part_number_loc_beg} new_part_pad = {hex(new_part_pad)} hex_loc_to_update_pointers {hex(hex_location_section*4)}")
            
        # Updating base file pointers
        update_pointer_data(destination_path,destination_path,-1,first_pointer,hex_location_section,offset_to_add,num_bytes,pointers_overwritten,0,hex_location_range_section)
        # Updating main character file pointers
        if args.main_file != "":
            update_main_pointer_data(args.main_file,args.main_file,first_pointer_main,hex_location_section,offset_to_add,args.req_file,num_bytes,pointers_overwritten,0,hex_location_range_section,overwrite=True)

        # Appending the 00000000 data
        append_hex_from_offset(destination_path,hex(new_part_pad),bytes.fromhex("00000000"))    

# Adding a part if set
# get part list -> get costume amount -> parse argument -> match part / format argument (set up all data / insert prim/diff colors) ->
# update image list (anything that will affect pointers we're adding) -> get material/animation pointers/data ->
# add material animation data (pad) -> add material data -> update pointers in material data ->
# add palette/array pointers (pad) -> add palette/array data (pad)
def add_parts(parts_to_add):
    """
    Adds parts to the character file in args (parts should be split into separate high and low poly lists).

    Args:
        tuple [str,str,str,str,int,int,int,str,list of int,list of int,int,int]:
            - 0 (str): Part to add to.
            - 1 (str): Material data.
            - 2 (str): Animation data.
            - 3 (str): Palette + array data.
            - 4 (int): Palette length.
            - 5 (int): Total palette amount.
            - 6 (int): Total array amount.
            - 7 (int): Size of textures.
            - 8 (list of int): Which palette pointers are 00000000s from entire model palette list.
            - 9 (list of int): Which array pointers are 00000000s from entire model array list.

    Returns:
        list of str: All part[0] indexes that have more than 1 part to point data to (ex: high-1-low-1).
    """
    # Setting variables
    pointers_ret = []

    # Going through parts we're going to add
    for part_iter,part in enumerate(parts_to_add):
        # Getting poly, number, and index
        if len(part[0].split("-")) < 2:
            error_message(f"Improper value given ({part[0]}). Follow this format poly-part-index:type-value-type-value. Exiting.")
            exit(1)
        try:
            part_poly = part[0].split("-")[0]
            part_number = int(part[0].split("-")[1])
            part_index = int(part[0].split("-")[2])
        except (IndexError,ValueError) as e:
            part_poly = part[0].split("-")[0]
            part_number = int(part[0].split("-")[1])
            part_index = -1

        # Setting boolean if this is last part / which poly
        last_part = (part_iter == len(parts_to_add) - 1)
        low_poly = (part_poly.lower()[:2] == "lo")

        # Getting how many images are in every part
        material_pointers,material_pointers_str,material_data,animation_pointers,animation_pointers_str,animation_data,hp_loc,lp_loc = get_common_parts(destination_path,args.main_file,args.attribute_offset,low_poly)
        images_amount_list = create_images_list(material_pointers_str)

        # Making sure index is within range, if not set to end
        if part_index > images_amount_list[part_number]-1 or part_index < 0:
            part_index = -1

        # Debug print statement for part numbers
        if args.debug:
            print(f"part number = {part_number} part index = {part_index} part = {part}")

        # Finding material/animation pointer locations to add to
        first_part_loc = material_pointers
        part_number_loc = int(first_part_loc,16)
        part_anim_loc = int(animation_pointers,16)
        
        # Go through list and add amount to find our part number location
        part_number_loc = get_part_pointer_append_location(destination_path,part_number,part_index,images_amount_list,first_part_loc,True)

        # Going through all images to find where to put the animation pointer
        part_anim_loc = get_part_pointer_append_location(destination_path,part_number,part_index,images_amount_list,hex(part_anim_loc),False)

        # Printing out where we're adding the pointers for the material and animation parts
        print(f"Adding material pointer at: \t\t{part_number_loc} (part_number_loc)")
        print(f"Adding material animation pointer at: \t{part_anim_loc} (part_anim_loc)")

        # Set modify_type from argument based on adding or removing a part, just adding for now
        modify_type = "add"

        # Adding data
        if modify_type[:3] == "add":
            # Adding animation pointers
            append_part_pointer(destination_path,destination_path,args.main_file,first_pointer_main,first_pointer,animation_pointers,part_anim_loc,False,animation_pointers_str,part_index,"",pointers_overwritten,hex_location_range_section)

            # ADDING ANIMATION (I'm not convinced this is even needed; adding pointers and pointing them to existing data should be fine)
            end_of_file_hex = hex(os.path.getsize(destination_path))
            if modify_type == "add":
                print(f"Writing {part[2]} to {destination_path}")
                append_hex_from_offset(destination_path,end_of_file_hex,bytes.fromhex(part[2]))

                # Padding with 00000000
                if len(part[2]) % 16 != 0:  # it doesn't end in 0x08 bytes
                    append_hex_from_offset(destination_path,hex(int(end_of_file_hex,16)+int(len(part[2])/2)), bytes.fromhex("00000000"))
                    
            # AT THIS POINT THE PART MATERIAL ANIMATION SHOULD BE ADDED

            # Adding pointer part
            append_part_pointer(destination_path,destination_path,args.main_file,first_pointer_main,first_pointer,first_part_loc,part_number_loc,True,material_pointers_str,part_index,"",pointers_overwritten,hex_location_range_section)

            # Adding new part data
            end_of_file_hex, last_pointer_eof, last_pointer_eof_read = get_last_pointer_info(destination_path)
            pointer_to_copy = last_pointer_eof_read[:4]
            palette_pointer_place = os.path.getsize(destination_path) + int(88/2) # 0x2c
            palette_pointer_place_hex = '{:04x}'.format(int(palette_pointer_place/4))
            array_pointer_place = os.path.getsize(destination_path) + int(8/2) # 0x04
            array_pointer_place_hex = '{:04x}'.format(int(array_pointer_place/4))

            # If there's more we want to add to this part we'll return needed info and do it later
            if len(part[0].split("-")) > 3:
                pointers_ret.append(part[0])

            # Debug print for where we're adding the part data
            if args.debug:
                print(f"Putting part material data at {end_of_file_hex} last_pointer_eof = {last_pointer_eof} last_pointer_eof_read = {last_pointer_eof_read} palette_pointer_place = {hex(palette_pointer_place)}")

            # Appending the part material data
            append_hex_from_offset(destination_path,end_of_file_hex,bytes.fromhex(part[1]))

            # Getting end of file for where to point part data to next
            end_of_file_hex = hex(os.path.getsize(destination_path))
            end_of_file_hex_section = '{:04x}'.format(int(int(end_of_file_hex,16)/4))

            # Setting if palette/array set so we can update pointers appropriately
            palette_set = part[4] > 0
            array_set = len(part[3]) != 0 and part[4] != int(len(part[3]) / 2)

            # Updating pointers, if modify_type == "add array" then we need to update 2 pointers in the part
            # Also may need to change how we find the pointers (palette_pointer_place) if other models have problems
            # if modify_type == "add palette":
            if array_set and palette_set:
                end_of_file_hex_array_pointer_section = '{:04x}'.format(int((int(end_of_file_hex,16) + (part[5]*4))/4)) # adding palette pointers size to end of file for array location
                write_hex_from_offset(destination_path,last_pointer_eof,array_pointer_place_hex+last_pointer_eof_read[-4:])
                write_hex_from_offset(destination_path,hex(array_pointer_place),palette_pointer_place_hex+end_of_file_hex_array_pointer_section)
                write_hex_from_offset(destination_path,hex(palette_pointer_place),pointer_to_copy+end_of_file_hex_section)
            elif palette_set:
                write_hex_from_offset(destination_path,last_pointer_eof,palette_pointer_place_hex+last_pointer_eof_read[-4:])
                write_hex_from_offset(destination_path,hex(palette_pointer_place),pointer_to_copy+end_of_file_hex_section)
            elif array_set:
                write_hex_from_offset(destination_path,last_pointer_eof,array_pointer_place_hex+last_pointer_eof_read[-4:])
                write_hex_from_offset(destination_path,hex(array_pointer_place),pointer_to_copy+end_of_file_hex_section)

            # AT THIS POINT THE PART MATERIAL SHOULD BE ADDED

            # Setting up for new part pointers
            padding_buffer = 1 if (part[5]+part[6]) % 2 != 0 else 0 # use this to add padding buffer for pointers

            # Adding new part palette pointers
            if palette_set:
                add_palette_array_pointers(destination_path,part[5],part[8],int(80/2),(4*part[6]),padding_buffer)

            # Adding new part array pointers
            if array_set:
                add_palette_array_pointers(destination_path,part[6],part[9],(part[7]+8),part[4],padding_buffer)

            # Padding with 00000000
            pad_file(destination_path, "00000000")

            # Appending palette/array data
            end_of_file_hex = hex(os.path.getsize(destination_path))
            print(f"Writing {part[3]} to {destination_path}")
            append_hex_from_offset(destination_path,end_of_file_hex,bytes.fromhex(part[3]))

    # # Padding end of file with 0000000000000000
    # pad_file(destination_path, "0000000000000000")

    return pointers_ret

def modify_parts():
    """
    Modifies or lists part info from a character file.

    Args:
        None

    Returns:
        None
    """
    # Getting all parts, ripping them from current file
    print("Getting parts...")

    # Setting variables
    parts_to_add = []
    parts_to_add_hp = []
    parts_to_add_lp = []
    part_full_info_list = [] # list of [material_pointer,animation_pointer,material_data,animation_data,tuple[prim,diff,palette,array],low_poly,part_number]
    
    # Finding attribute offset
    if args.attribute_offset == "":
        args.attribute_offset = get_attribute_offset(args.main_file,args.req_file)

    # Getting common parts (material/animation pointers/data) for high poly
    material_pointers,material_pointers_str,material_data,animation_pointers,animation_pointers_str,animation_data,hp_pointer,lp_pointer = get_common_parts(destination_path,args.main_file,args.attribute_offset)
    part_full_info_list = create_parts_list(destination_path,part_full_info_list,material_pointers_str,animation_pointers_str,False)

    # Getting common parts (material/animation pointers/data) for low poly (making sure there are different low poly parts)
    if hp_pointer != lp_pointer:
        material_pointers,material_pointers_str,material_data,animation_pointers,animation_pointers_str,animation_data,hp_pointer,lp_pointer = get_common_parts(destination_path,args.main_file,args.attribute_offset,True)
        part_full_info_list = create_parts_list(destination_path,part_full_info_list,material_pointers_str,animation_pointers_str,True)

    # Listing parts
    if args.list_parts:
        list_parts(part_full_info_list)
        exit(0)

    # Looking for costume amount through animation data in parts list
    costume_amount = 0
    for looking_for_costume in part_full_info_list:
        costume_amount = count_costumes(looking_for_costume[3])
        if costume_amount != 0:
            print(f'Costume amount ({costume_amount}) found in {looking_for_costume[3]}')
            break
    
    # Parsing and formatting the argument
    parts_arg_list = args.add_part.split(',')
    for part in parts_arg_list:
        num = part.split(':')[0]
        type = part.split(':')[1]
        prim_value = [False,"",-1]; diff_value = [False,"",-1]; palette_value = [False,"",-1]; array_value = [False,"",-1]

        # Going through argument past index to populate part exisiting, values, & order (may not need order now that we split value with part)
        type_arg_split = type.split('-')
        for types_in_arg_iter,types_in_arg in enumerate(type_arg_split):
            if 'prim' in types_in_arg.lower() or 'primitive' in types_in_arg.lower():
                prim_value = [True,type_arg_split[types_in_arg_iter+1],types_in_arg_iter]
            if 'diff' in types_in_arg.lower() or 'diffused' in types_in_arg.lower():
                diff_value = [True,type_arg_split[types_in_arg_iter+1],types_in_arg_iter]
            if 'palette' in types_in_arg.lower():
                palette_value = [True,type_arg_split[types_in_arg_iter+1],types_in_arg_iter]
            if 'array' in types_in_arg.lower():
                array_value = [True,type_arg_split[types_in_arg_iter+1],types_in_arg_iter]
        
        # Printing argument given
        print(f"Part arguments given: prim_value = {prim_value} diff_value = {diff_value} palette_value = {palette_value} array_value = {array_value}")

        # Determing type based on types available and using a weighted list where importance goes array,palette,prim,diff
        type_change_check = [prim_value[0],diff_value[0],palette_value[0],array_value[0]]
        type_material, type_anim, type = part_type_weighted_list(part_full_info_list,prim_value[0],diff_value[0],palette_value[0],array_value[0])
        # print(f"type = {type}\nmaterial = {type_material}\nanim = {type_anim}")

        # Checking if part type has changed and removing values, if so make sure to continue
        if type_change_check != type:
            check_to_continue = False # If anything is changed but lighting than we need to ask the user if they want to continue adding this part
            removed_value_string = "\nAny removed values should be given a different part type if important, check with the character you're working with and try to match what you need with a part that already has those settings (prim,diff,palette,array). Use command -list_parts to get a list of parts with info."
            print(f"Could not use type given (prim,diff,palette,array), type given is {type_change_check} changed to {type}, changing...\n")
            if type_change_check[0] != type[0]:
                if type_change_check[0]:
                    print(f"REMOVED primitive values given.\n{removed_value_string}")
                    prim_value = [False,"",-1]
                check_to_continue = True
            if type_change_check[1] != type[1]:
                if type_change_check[1]:
                    print(f"REMOVED light values given.\n{removed_value_string}")
                    diff_value = [False,"",-1]
                    check_to_continue = True # only check if lighting was removed
            if type_change_check[2] != type[2]:
                if type_change_check[2]:
                    print(f"REMOVED palette values given.\n{removed_value_string}")
                    palette_value = [False,"",-1]
                check_to_continue = True
            if type_change_check[3] != type[3]:
                if type_change_check[3]:
                    print(f"REMOVED array values given.\n{removed_value_string}")
                    array_value = [False,"",-1]
                check_to_continue = True
            print(f"\nCouldn't match the part to be added with parts in the character file (if it's primitive,light,palette,array). Check with the character you're working with and try to match what you need with a part that already has those settings (prim,diff,palette,array). Use command -list_parts to get a list of parts with info.\n")

            # Asking user if they want to continue
            if check_to_continue:
                continue_adding_part = input("Would you like to continue adding the part? Any missing or removed color values will be duplicated from other part data or filled with 0s. Y/N\n")
                if continue_adding_part.upper() != 'Y':
                    exit(0)
            
        # Insert prim/lights into our material/anim data
        if prim_value[0] or diff_value[0]:
            print("Inserting prim/diff...")
            # print(f"type_material = {type_material}\ntype_anim = {type_anim}")

            # Padding with 0s
            if prim_value[0]:
                prim_value[1] = pad_part_color_values(prim_value[1],8,costume_amount)
            if diff_value[0]:
                diff_value[1] = pad_part_color_values(diff_value[1],16,costume_amount)

            # Replacing material and material animation script
            if prim_value[0]:
                type_material = type_material[0:int("0x0050",16)*2]+prim_value[1][:8]+type_material[int("0x0050",16)*2+8:len(type_material)]
            if diff_value[0]:
                type_material = type_material[0:int("0x0060",16)*2]+diff_value[1][:8]+type_material[int("0x0060",16)*2+8:len(type_material)]
                type_material = type_material[0:int("0x0064",16)*2]+diff_value[1][8:16]+type_material[int("0x0064",16)*2+8:len(type_material)]
            type_anim = replace_cost_anim(type_anim,prim_value[1],diff_value[1])
            # print(f"type_material = {type_material}\ntype_anim = {type_anim}")

        # Determining size of data we need to insert (palettes/textures)
        # TODO: Change how we determine size of textures
        # TODO: Change how we find array texture amount when palette isn't set
        palette_size_amount = 0     # size of entire palette data
        array_size_amount = 0       # size of entire array data
        array_pointer_amount = 0    # total amount of array pointers (including blank ones [00000000])
        palette_pointer_amount = 0  # total amount of palette pointers (including blank ones [00000000])
        array_amount = 0            # actual amount of array pointers that point to data and aren't 0s
        palette_amount = 0          # actual amount of palette pointers that point to data and aren't 0s
        array_data_size = 0         # size of textures
        palette_texture_count = []  # list of which palette pointers are filled (for palette/array parts)
        array_texture_count = []    # list of which array pointers are filled

        # Splitting based on if array/palette or both
        if type[2] and type[3]: # if palette and array
            palette_type_index = type_material[92:96]       # palette pointer
            array_type_index = type_material[12:16]         # array pointer
            array_pointer_amount = abs(int(array_type_index,16)-int(palette_type_index,16))
            palette_pointer_amount = array_pointer_amount
            palette_amount = array_pointer_amount
            array_amount = array_pointer_amount
            empty_catch = 0

            # Going through part arrays to find out how much data there is
            array_texture_count,array_amount,array_size_amount,array_data_size = populate_palette_array_pointer_info(destination_path,array_type_index,array_pointer_amount,False)

            # Going through part palettes to find out how much data there is
            palette_texture_count,palette_amount,palette_size_amount,empty_catch = populate_palette_array_pointer_info(destination_path,palette_type_index,array_pointer_amount,True)

        # Splitting argument if palette
        elif type[2]: # if palette
            palette_size_amount = int("0x0028",16) * costume_amount
            palette_pointer_amount = costume_amount
            for p_i in range(costume_amount):
                palette_texture_count.append(1)

        # Splitting argument if array
        elif type[3]: # if array
            # Going to next pointer and seeing distance between to determine array amount
            array_type_index = type_material[12:16]
            next_pointer_index = hex(int(type_material[8:12],16) * 4)
            next_pointer_index = read_hex_from_offset(destination_path,next_pointer_index,4)
            array_pointer_amount = abs(int(array_type_index,16)-int(next_pointer_index[4:8],16))

            # Going through array indexes
            array_texture_count,array_amount,array_size_amount,array_data_size = populate_palette_array_pointer_info(destination_path,array_type_index,array_pointer_amount,False)

        # Padding array/palette argument
        if type[2]: # if palette
            if array_pointer_amount == 0:
                palette_value[1] = pad_part_color_values(palette_value[1],80,costume_amount)
            else:
                palette_value[1] = pad_part_color_values(palette_value[1],80,palette_amount)
        if type[3]: # if array
            array_value[1] = pad_part_color_values(array_value[1],array_data_size*2+16,array_amount) # 16 for '00000000 00000000' between textures

        # Adding formatted data
        data_to_add = palette_value[1]+array_value[1]
        #                    0   1             2         3           4                   5                      6                    7               8                     9                    
        parts_to_add.append([num,type_material,type_anim,data_to_add,palette_size_amount,palette_pointer_amount,array_pointer_amount,array_data_size,palette_texture_count,array_texture_count])

        # Adding to proper poly list
        if num.split("-")[0].lower()[:2] == "lo":
            parts_to_add_lp.append([num,type_material,type_anim,data_to_add,palette_size_amount,palette_pointer_amount,array_pointer_amount,array_data_size,palette_texture_count,array_texture_count])
        else:
            parts_to_add_hp.append([num,type_material,type_anim,data_to_add,palette_size_amount,palette_pointer_amount,array_pointer_amount,array_data_size,palette_texture_count,array_texture_count])

        # Printing out part breakdown
        print(f"Part conversion breakdown: {[num,type_material,type_anim,data_to_add,palette_size_amount,palette_pointer_amount,array_pointer_amount,array_data_size,palette_texture_count,array_texture_count]}")

    # Finding first part location
    first_part_loc = material_pointers
    first_part_loc_d = read_hex_from_offset(file_path,first_part_loc,num_bytes)
    first_part_loc_d = hex(int(first_part_loc_d[-4:],16) * 4) # pointer to first part
    
    # Debug printing first part
    if args.debug:
        print(f"First part should be at: {first_part_loc_d}")

    # Adding low/high poly parts
    leftover_parts = add_parts(parts_to_add_lp)
    append_leftover_parts(leftover_parts)
    leftover_parts = add_parts(parts_to_add_hp)
    append_leftover_parts(leftover_parts)

    # Find all high/low poly parts being added
    high_parts_added_amount = args.add_part.count("hi")
    low_parts_added_amount = args.add_part.count("lo")
    odd_parts_amount_high = high_parts_added_amount % 2 != 0
    odd_parts_amount_low = low_parts_added_amount % 2 != 0
    
    # Debug statement for how many high/low poly parts there are
    if args.debug:
        print(f"total high parts = {high_parts_added_amount} total low parts = {low_parts_added_amount}")

    # Pad both high/low sections
    material_pointers,material_pointers_str,material_data,animation_pointers,animation_pointers_str,animation_data,hp_loc,lp_loc = get_common_parts(destination_path,args.main_file,args.attribute_offset,True)
    pad_pointer_parts(odd_parts_amount_low,animation_pointers,animation_pointers_str)
    pad_pointer_parts(odd_parts_amount_low,material_pointers,material_pointers_str)

    material_pointers,material_pointers_str,material_data,animation_pointers,animation_pointers_str,animation_data,hp_loc,lp_loc = get_common_parts(destination_path,args.main_file,args.attribute_offset,False)
    pad_pointer_parts(odd_parts_amount_high,animation_pointers,animation_pointers_str)
    pad_pointer_parts(odd_parts_amount_high,material_pointers,material_pointers_str)

    # Padding end of file with 0000000000000000
    pad_file(destination_path, "0000000000000000")

    # need to reupdate hex_location_section and offset_to_add

# Printing list if set
if args.list_parts:
    modify_parts()

# Updating base file pointers
update_pointer_data(file_path,destination_path,-1,first_pointer,hex_location_section,offset_to_add,num_bytes,pointers_overwritten,0,hex_location_range_section)

# Updating main character file pointers
if args.main_file != "":
    update_main_pointer_data(args.main_file,args.main_file,first_pointer_main,hex_location_section,offset_to_add,args.req_file,num_bytes,pointers_overwritten,0,hex_location_range_section,overwrite=True)

# If we're adding a file to the output
if file_to_add_path != "":
    # Auto setting first pointer in file_to_add
    if first_pointer_fta == "-1":
        first_pointer_fta = find_first_pointer(file_to_add_path)
        if debug:
            print(f"First pointer in {os.path.basename(file_to_add_path_temp)} set to {first_pointer_fta}")

    # If no pointer in file we're adding then we just append to the location
    # if int(first_pointer_fta, 16) == 0:
    if first_pointer_fta == "-1" or first_pointer_fta == "-2":
        try:
            with open(file_to_add_path, 'rb') as f:
                file_to_add_data = f.read()
                append_hex_from_offset(destination_path,hex_location,file_to_add_data)

            # Updating main file if we're not appending to end of character file
            if args.main_file != "" and int(hex_location,16) < os.path.getsize(file_path):
                update_main_pointer_data(args.main_file,args.main_file,first_pointer_main,hex_location_section,os.path.getsize(file_to_add_path),args.req_file,num_bytes,pointers_overwritten,hex_location_range_section,overwrite=True)
        except FileNotFoundError:
            error_message(f"Error: The file {file_to_add_path} was not found.")
        except Exception as e:
            error_message(e)
        exit(0)

    # Determining last pointer based on DF command and what to update it to based on first pointer in file_to_add
    end_pointer_loc = find_last_pointer_original_character(file_path)
    end_pointer_loc_content = read_hex_from_offset(file_path, end_pointer_loc, num_bytes)
    first_pointer_fta_test = find_first_pointer(file_to_add_path)
    first_pointer_fta_test_offset = hex(int(first_pointer_fta_test,16)+int(hex_location,16))

    # Getting last pointer in file_to_add to make it point back to the end of the file
    end_pointer_loc_fta = find_last_pointer(file_to_add_path) # use this with end_pointer_loc_content
    pointer_connect = '{:04x}'.format(int(int(first_pointer_fta_test_offset,16) / 4))
    write_hex_from_offset(destination_path,end_pointer_loc,pointer_connect)
    if debug:
        print(f"{end_pointer_loc}: changing {end_pointer_loc_content} to {pointer_connect} in {os.path.basename(destination_path)}")

    try:
        # Converting file_to_add to a ROM model (from 1 to 2 pointers per pointer command)
        if convert:
            # Define the arguments to pass to the script
            python_convert_path = os.path.join(current_python_file_directory, "ssb_binary_model_converter.py")
            arguments = ["-file", file_to_add_path, "-output", file_to_add_path_temp, "-offset", hex_location, "-palette_costume", args.palette_costume, "-original_character_offset", args.original_character_offset, "-original_character_file_size", args.original_character_file_size]
            if debug:
                arguments.append("-debug")
            command = [python_version, python_convert_path] + arguments

            # Converting file_to_add
            result = subprocess.run(command, capture_output=True, text=True, check=True)

            # Printing output
            print(f"~Converting {os.path.basename(file_to_add_path)}~\n\n{result.stdout}")

            if debug and result.stderr:
                error_message(f"~Errors from {args.o}:~\n\n{result.stderr}")
        # Updating file_to_add pointers
        else:
            # Copying file_to_add
            shutil.copy(file_to_add_path, file_to_add_path_temp)

            # Setting up to update file_to_add pointers
            file_size = int(os.path.getsize(file_to_add_path))
            hex_content = read_hex_from_offset(file_to_add_path, first_pointer_fta, num_bytes)
            current_location = first_pointer_fta
            pointers_overwritten = 0

            # Getting file_to_add offsets from where we're adding to apply to the pointers
            fta_base_offset = get_base_offset_ROM(file_to_add_path)
            fta_base_offset_difference = int(abs(int(fta_base_offset,16) - hex_location_section))
            fta_pointer_difference = int(int(fta_base_offset,16)*4)

            # If our base offset in file_to_add is more than the offset of where we're putting it, then we need to subtract instead of add
            if int(fta_base_offset,16) > hex_location_section:
                fta_pointer_difference = fta_pointer_difference * -1
                fta_base_offset_difference = fta_base_offset_difference * -1

            # Debug printing
            if debug:
                print(f"Applying difference of {hex(fta_base_offset_difference)} to pointers in {os.path.basename(file_to_add_path_temp)}")
                print(f"file_to_add: first_pointer = {first_pointer_fta} which is \t\t{hex_content}")
                print(f"file_to_add: base_offset   = {fta_base_offset} pointer_difference = \t{fta_pointer_difference}")

            # Applying offset to pointers
            update_pointer_data(file_to_add_path,file_to_add_path_temp,-1,current_location,hex_location_section,fta_base_offset_difference,num_bytes,pointers_overwritten,force_offset=fta_pointer_difference,hex_location_range_section=hex_location_range_section)
            
            # Updating main file pointers if we're not appending file to end of character file
            if args.main_file != "" and int(hex_location,16) < os.path.getsize(file_path):
                update_main_pointer_data(args.main_file,args.main_file,first_pointer_main,hex_location_section,os.path.getsize(file_to_add_path),args.req_file,num_bytes,pointers_overwritten,0,hex_location_range_section,overwrite=True)

        # Replacing last pointer in file we're adding to the last pointer from the base file
        end_pointer_loc_content = end_pointer_loc_content[:4]
        write_hex_from_offset(file_to_add_path_temp,end_pointer_loc_fta,end_pointer_loc_content)
        if debug:
            print(f"{end_pointer_loc_fta}: changing FFFF to {end_pointer_loc_content} in {os.path.basename(file_to_add_path_temp)}")

        # Opening temporary file to append with
        with open(file_to_add_path_temp, 'rb') as f:
            file_to_add_data = f.read()
            append_hex_from_offset(destination_path,hex_location,file_to_add_data)

        # Deleting temporary file we used to modify pointers with
        if os.path.exists(file_to_add_path_temp):
            os.remove(file_to_add_path_temp)
    except subprocess.CalledProcessError as e:
        error_message(e.stderr)
    except Exception as e:
        error_message(e)

# Modifying part data
if args.add_part != "" or args.list_parts:
    modify_parts()

# Updating fro (internal file resource offset) file
update_fro_file(destination_path,args.internal_file_resource_offset)

# Overwriting if set
overwrite_file(source_path,destination_path)