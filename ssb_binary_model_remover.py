# Removes data from F3DEX2 binary model while updating pointers.

# Copyright (C) 2025 Thomas Rader


import shutil
import os
import copy
import subprocess
import re
from inspect import currentframe, getframeinfo
from ssb_binary_model_arguments import args
# from ssb_binary_model_functions import read_hex_from_offset, write_hex_from_offset, remove_hex_from_range, backup_main_file, overwrite_file, find_first_pointer_original_character, find_last_pointer_original_character, palette_regex, texture_regex, de_or_df_regex, db_regex, vertice_regex, f2_regex, f3_regex, f4_regex, f5_regex, update_pointer_data
from ssb_binary_model_functions import *
from ssb_binary_model_main import update_main_pointer_data

def error_message(e,cf=currentframe()):
    print(f'File "{os.path.basename(getframeinfo(cf).filename)}", line {cf.f_lineno}, An error occurred: \n{e}\n')

def print_list(list,statement):
    for item in list:
        print(f"{statement} {str(item)}")

def find_image_size_tile(command,format):
    """
    Returns the size of an image with the given F2 command for textures.

    Args:
        f2_command (str): F2 command for textures that gives us data for size
        format (str): Image format, ex: CI4, CI8, RGBA16, RGBA32, etc.

    Returns:
        int: Decimal size of image.
    """
    uls = command[2:5]
    ult = command[5:8]
    lrs = command[10:13]
    lrt = command[13:16]

    width = int(lrs,16) - int(uls,16)
    height = int(lrt,16) - int(ult,16)

def get_image_size(command,format):
    """
    Returns the size of an image with the given F3 command for textures.

    Args:
        command (str): F3 command for textures that gives us data for size.
        format (str): Image format, ex: CI4, CI8, RGBA16, RGBA32, etc. Give the full command that has the format, ex: F55000000700C030.

    Returns:
        int: Decimal size of image.
    """
    lrs = command[10:13]
    lrs = hex(int(lrs,16) - 1)

    format_rip = format[2:4] # Getting F5XX from F5 command
    binary_format = bin(int(format_rip,16))[2:] # Getting binary string
    binary_format = binary_format.zfill(len(format_rip) * 4) # Filling with 0's
    fmt = binary_format[0:3]
    siz = binary_format[3:5]

    data_size = int(siz,2) * int(lrs,16)

    # Printing fmt/siz debug statement
    if args.debug:
        print(f"command = {command} format_rip = {format_rip} binary_format = {binary_format}")
        print(f"fmt = {fmt} siz = {siz} lrs = {lrs} data_size = {data_size}")

    return data_size


def get_vertice_size(command):
    """
    Returns the size of vertices loading given 01 command for vertices.

    Args:
        command (str): 01 command for vertices that gives us data for size.

    Returns:
        int: Decimal size of what's about to be loaded with vertice command.
    """
    command = command[3:5] # Getting 010XX from 01 command
    binary_command = bin(int(command,16))[2:] # Getting binary string
    binary_command = binary_command.zfill(len(command) * 4) # Filling with 0's

    data_size = int(binary_command,2) * 16 # Each vertice is 16 bytes

    # Printing data_size debug statement
    if args.debug:
        print(f"command = {command} binary_command = {binary_command} data_size = {data_size}")

    return data_size


def find_closest_command(file_path,location,command):
    """
    Finds closest dl command to the location given and returns the command and location

    Args:
        file_path (str): Source file.
        location (str): Where we start looking in hexadecimal.
        command (str): Command we're looking for.

    Returns:
        list of str,str: Location of hexadecimal command; Hexadecimal command data read from binary file
    """
    # Setting variables
    return_command = []
    starting_loc = location
    file_size = int(os.path.getsize(file_path))
    data = read_hex_from_offset(file_path, location, 8).upper()
    closest = 99999999999

    # Looking forward first
    while 1:
        # Setting decimal value to make sure we don't read over file size
        reading_loc_dec = int(location,16)
        
        # If at the end of the file, exit.
        if reading_loc_dec >= file_size:
            break

        # If we find our command then set our return_command and how close this is from our starting location to see if there's a closer one.
        if command.match(data):
            closest = int(location,16) - int(starting_loc,16)
            return_command = [location,data]
            break

        # Breaking if DF command found (end of display list)
        if de_or_df_regex.match(data):
            break

        # Moving forward
        location = hex(int(location,16) + 8)
        data = read_hex_from_offset(file_path, location, 8).upper()

    # Resetting variables
    location = starting_loc
    data = read_hex_from_offset(file_path, location, 8).upper()

    # Looking backwards for possible other command candidate
    while 1:
        # Setting decimal value to make sure we don't read over file size
        reading_loc_dec = int(location,16)
        
        # If at the beginning of the file, break.
        if reading_loc_dec <= 0:
            break

        # If we find our command and are closer than our possible previous one, then update return_command with this command.
        if command.match(data):
            if closest >= int(starting_loc,16) - int(location,16):
                return_command = [location,data]
            break

        # Breaking if DF or DB command found (end of display list or beginning of)
        if de_or_df_regex.match(data) or db_regex.match(data):
            break

        # Moving backwards
        location = hex(int(location,16) - 8)
        data = read_hex_from_offset(file_path, location, 8).upper()
    return return_command

def get_command_list(file_path,command,first_pointer):
    """
    Returns every command found in the file along with the location.

    Args:
        file_path (str): Source file.
        command (str): Command we're looking for like palettes, textures, vertices.
        first_pointer (str): Hexadecimal location of our first pointer in the file.

    Returns:
        list of str,str,int: Location of hexadecimal data; Hexadecimal data read from binary file; Size of data
    """
    command_list = []
    command_size = 0
    file_size = int(os.path.getsize(file_path))
    next_location = hex(int(first_pointer, 16))
    data = read_hex_from_offset(file_path, next_location, 4)
    full_command = read_hex_from_offset(file_path, hex(max(0,int(next_location,16)-4)), 8).upper()
    
    # Determining index values
    while 1:
        # Setting decimal value to make sure we don't read over file size
        reading_loc_dec = int(next_location,16)
        
        # If at the end of the file, exit.
        if reading_loc_dec >= file_size:
            return command_list

        if command.match(full_command):
            # Need to find size of the data that we load
            # Palettes = 0x20(need to fix); Textures = end of closest F2 command; Vertices = parse 01 command
            if command == palette_regex:
                # Need to check format type; currently not working for all format types
                
                command_size = int("0x20",16)
            elif command == texture_regex:
                # Keeping this here for possible use later
                # We use the nearest F2 command to find the tile descriptor and the size used for our FD command to display the texture
                # We then use that tile descriptor to find the F5 command with the same descriptor to find the format type and bits per texel to find the size of data
                # We do this instead of F3/F4 commands that actually load the data because we are finding our duplicate texture data based off our FD commands
                # closest_f2_command = find_closest_command(file_path,hex(max(0,int(next_location,16)-4)),f2_regex)
                # if not closest_f2_command:
                #     error_message(f"Couldn't find F2 command at {next_location}, exiting")
                #     exit(1)
                # tile_descriptor = closest_f2_command[1][9]
                # f5_tile_regex = re.compile(r'F5[0-9,A-F]{6}0'+tile_descriptor+r'[0-9,A-F]{6}')
                # closest_f5_command = find_closest_command(file_path,hex(max(0,int(next_location,16)-4)),f5_tile_regex)
                # print(f"closest f2 command to {next_location} is {closest_f2_command[1]}")
                # print(f"closest f5 command to {next_location} is {closest_f5_command[1]}")

                closest_f3_command = find_closest_command(file_path, hex(max(0,int(next_location,16)-4)), f3_regex)
                if not closest_f3_command:
                    error_message("Couldn't find F3 commands, F4 command configuration not working yet. Exiting.")
                    exit(1)
                    # closest_f4_command = find_closest_command(file_path, hex(max(0,int(next_location,16)-4)), f4_regex)
                else:
                    tile_descriptor = closest_f3_command[1][9]
                    f5_tile_regex = re.compile(r'F5[0-9,A-F]{6}0'+tile_descriptor+r'[0-9,A-F]{6}')
                    closest_f5_command = find_closest_command(file_path,hex(max(0,int(next_location,16)-4)),f5_tile_regex)
                    if not closest_f5_command:
                        error_message(f"Couldn't find F5 command at {next_location} with {command}. Exiting.")
                        exit(1)
                    if args.debug:
                        print(f"closest f3 command to {next_location} is {closest_f3_command[1]}")
                        print(f"closest f5 command to {next_location} is {closest_f5_command[1]}")
                    command_size = get_image_size(closest_f3_command[1],closest_f5_command[1]) + 4
            elif command == vertice_regex:
                command_size = get_vertice_size(full_command)

            # Printing command debug statement
            if args.debug:
                print(f"{str(command)[12:20]} at {next_location} is {full_command} with size {command_size}")

            # Palette commands other than FD10 currently not functioning (remove this if statement once they are)
            if not (command == palette_regex and full_command[0:4] != "FD10"):
                # Appending command to our return list
                command_list.append([hex(max(0,int(next_location,16)-4)), full_command, command_size])
        
        # Finding next pointer location
        next_location = hex(int(str(data[:4]).upper(),16) * 4)
        data = read_hex_from_offset(file_path, next_location, 4)
        full_command = read_hex_from_offset(file_path, hex(int(next_location,16)-4), 8).upper()

def overlapping_iter_list(command_list):
    """
    Returns list with overlapping commands removed.

    Args:
        command_list (list):
            - list of
                - str: command location
                - str: command
                - int: command size

    Returns:
        command_list (list): Modified with overlapping commands removed.
            - list of
                - str: command location
                - str: command
                - int: command size
    """
    new_list = []
    iter_overlapping_list = []
    for remove_list_iter, remove_item in enumerate(command_list):
        # Getting data locations
        loc_beg = int(remove_item[1][-4:],16) * 4
        loc_end = (int(remove_item[1][-4:],16) * 4) + remove_item[2]

        # Going through list (nested) to see if any other values are in this range without being the same
        for remove_list_iter_nested, remove_item_nested in enumerate(command_list):
            # Skip current
            if remove_item_nested == remove_item:
                continue
            
            # Getting nested data locations
            loc_beg_nest = int(remove_item_nested[1][-4:],16) * 4
            loc_end_nest = (int(remove_item_nested[1][-4:],16) * 4) + remove_item_nested[2]

            # Checking if the ranges are overlapping at all
            overlapping = False
            if loc_beg_nest > loc_beg and loc_beg_nest < loc_end:
                iter_overlapping_list.append(remove_list_iter_nested)
                iter_overlapping_list.append(remove_list_iter)
                overlapping = True
            elif loc_end_nest > loc_beg and loc_end_nest < loc_end:
                iter_overlapping_list.append(remove_list_iter_nested)
                iter_overlapping_list.append(remove_list_iter)
                overlapping = True

            # If any overlapped we need to update our range values to help check for others
            if overlapping:
                if loc_beg_nest < loc_beg:
                    loc_beg = loc_beg_nest
                if loc_end_nest > loc_end:
                    loc_end = loc_end_nest

    # Removing duplicates in iter list
    iter_overlapping_list = list(set(iter_overlapping_list))

    # Print debugging
    if args.debug:
        for overlap in iter_overlapping_list:
            print(f"{overlap}: overlap in command_list = {command_list[overlap]}")

    # Creating new list
    for command_iter in range(len(command_list)):
        if command_iter not in iter_overlapping_list:
            new_list.append(command_list[command_iter])

    return new_list

def create_boolean_list(command_list):
    """
    Returns list of booleans that determine if the command data location is unique so we delete it properly.

    Args:
        command_list (list):
            - list of
                - str: command location
                - str: command
                - int: command size
            - str: original command location to point to after removing this returned command.

    Returns:
        list of bool: List representing which commands need to be deleted based on unique locations.
        
    TODO:   
        - Check for size and deal with accordingly (some vertices extend data so can't just delete).
        (just checking if data and size are set right now, taking assumption it's properly set to the right location already)
    """
    locations_list = []
    boolean_list = []
    for item in command_list:
        data_location = hex(int(item[0][1][-4:],16) * 4)
        data_set = [data_location,item[0][2]]
        # print(f"data location bool list = {data_location} command = {item[0][1]} com = {item}")
        if item[0][2] % 8 != 0:
            boolean_list.append(False)
        elif data_set not in locations_list:
            locations_list.append(data_set)
            boolean_list.append(True)
        else:
            boolean_list.append(False)
    return boolean_list


def remove_duplicate_commands(file_path,destination_path,main_path,command_list,overwrite,pointers_overwritten=0,debug=False,return_list=False):
    """
    Removes duplicate data in command_list.

    Args:
        file_path (str): Source file.
        destination_path (str): Output file.
        main_path (str): Main file path.
        command_list (list of str,str,int): location; command; size
        overwrite (bool): Overwrites file_path.
        pointers_overwritten (int): Keeps track of how many pointers we've overwritten.
        debug (bool): Prints debug statements.

    Returns:
        list of 
            - list of
                - str: command location
                - str: command
                - int: command size
            - str: original command location to point to after removing this returned command.
            
    TODO:   
        - Determine if we should only add data divisibile by 8 to the remove_list (already not removing it when deleting).
        - Instead of taking duplicate data out, see if it can be removed properly.
    """
    # Setting variables
    remove_list = []
    command_data = {}

    # Going through and checking for overlapping data (just removing from list for now)
    command_list = overlapping_iter_list(command_list)

    # Going through command_list and finding duplicate data in binary file
    for command_iter in range(len(command_list)):
        # data_location = last 4 hex digits of the command * 4
        data_location = hex(int(command_list[command_iter][1][-4:],16) * 4)
        data = read_hex_from_offset(file_path,data_location,command_list[command_iter][2])
        if data not in command_data:
            command_data[data] = [command_list[command_iter],data_location]
        else:
            original_command_location = command_data.get(data)[1]
            if data_location != original_command_location:
                remove_list.append([command_list[command_iter],original_command_location])

    # Return list before any modications (for debugging)
    if return_list:
        return remove_list

    # Creating a boolean list to only delete unique data locations once
    remove_bool_list = create_boolean_list(remove_list)

    # Going through and deleting the data
    for remove_list_iter, remove_item in enumerate(remove_list):
        # Getting data location
        removed_data_location = hex(int(remove_item[0][1][-4:],16) * 4)

        # Using bool list to make sure we don't delete data locations that have already been deleted
        if remove_bool_list[remove_list_iter]:
            # Get delete range
            ending_range = hex(int(removed_data_location,16) + remove_item[0][2])
            delete_range = removed_data_location+"-"+ending_range

            if debug:
                print(f"{remove_item[0][0]}: command {remove_item[0][1]} deleting {delete_range} removed_data_location = {removed_data_location} AT {remove_list_iter}")

            # Delete the data in the file
            delete_data(file_path,destination_path,main_path,delete_range,overwrite,pointers_overwritten,debug)

            # Updating values in remove_list
            for iter_nested,value_nested in enumerate(remove_list):
                # Skip if same item we're already deleting
                # if iter_nested == remove_list_iter:
                #     continue
                # if item_value == remove_item:
                #     continue
                # Skip if this pointer is after the location of the data we're deleting
                # if int(item_value[0][1][-4:],16) < int(remove_item[0][1][-4:],16):
                #     continue
                # print(f"subtracting from {item_value[0][1]} due to {remove_item[0][1]} INT: {int(item_value[0][1][-4:],16)} > {int(remove_item[0][1][-4:],16)}")
                
                # Updating new command
                item_command = value_nested[0][1]

                # Checking pointer to data
                if int(value_nested[0][1][-4:],16) > int(remove_item[0][1][-4:],16):
                    item_command_location = (int(item_command[-4:],16) * 4) - remove_list[remove_list_iter][0][2]
                    item_command_location = '{:04x}'.format(int(item_command_location/4))
                    item_command = item_command[:-4] + item_command_location
                # Checking pointer to next pointer
                if int(value_nested[0][1][-8:-4],16) > int(remove_item[0][1][-4:],16):
                    item_command_location = (int(item_command[-8:-4],16) * 4) - remove_list[remove_list_iter][0][2]
                    item_command_location = '{:04x}'.format(int(item_command_location/4))
                    item_command = item_command[:-8] + item_command_location + item_command[-4:]
                # Updating the command in the list
                remove_list[iter_nested][0][1] = item_command

                # Updating the location of the command in the list
                if int(value_nested[0][0],16) > int(remove_item[0][1][-4:],16)*4:
                    remove_list[iter_nested][0][0] = hex(int(value_nested[0][0],16) - remove_list[remove_list_iter][0][2])
                # Updating new pointer locations
                if int(value_nested[1],16) > int(remove_item[0][1][-4:],16)*4:
                    remove_list[iter_nested][1] = hex(int(value_nested[1],16) - remove_list[remove_list_iter][0][2])

                # if (int(item_command[-4:],16) * 4) < 0:
                #     print(f"ERROR {(int(item_command[-4:],16) * 4)} < 0.")
                #     exit(1)

        # Changing hanging pointer data in output file so deleted duplicate data isn't being used
        new_data_location_section = '{:04x}'.format(int(int(remove_list[remove_list_iter][1],16)/4))

        # We have to format the new string to 16 characters, with possible leading 0s
        new_command = "0x"+'{:016x}'.format(int(remove_list[remove_list_iter][0][1][:-4] + new_data_location_section,16))
        write_hex_from_offset(destination_path,remove_list[remove_list_iter][0][0],new_command[2:])
        if debug:
            print(f"{remove_list[remove_list_iter][0][0]}: changing {remove_list[remove_list_iter][0][1]} to {new_command} in {os.path.basename(destination_path)}")
    return remove_list

def remove_extra(file_path,destination_path,main_path,overwrite=False,remove_palettes=True,remove_textures=True,remove_vertices=True,pointers_overwritten=0,debug=False):
    """
    Removes duplicate palette, texture, and vertice data from model file.

    Args:
        file_path (str): Source file.
        destination_path (str): Output file.
        main_path (str): Main file.
        overwrite (bool): Set to overwrite file_path.
        remove_palettes (bool): Removes extra palettes.
        remove_textures (bool): Removes extra textures.
        remove_vertices (bool): Removes extra vertices.
        pointers_overwritten (int): How many pointers we've overwritten.
        debug (bool): Prints debug statements.

    Returns:
        None
    """
    # Setting variables
    first_pointer = find_first_pointer_original_character(file_path)

    # Getting list of palettes
    if remove_palettes:
        palettes = get_command_list(destination_path,palette_regex,first_pointer)
        palettes_copy = copy.deepcopy(palettes)
        remove_palettes = remove_duplicate_commands(file_path,destination_path,main_path,palettes_copy,overwrite,pointers_overwritten,debug)

    # Getting list of textures
    if remove_textures:
        textures = get_command_list(destination_path,texture_regex,first_pointer)
        textures_copy = copy.deepcopy(textures)
        # textures_copy2 = copy.deepcopy(textures)
        # remove_textures_before = remove_duplicate_commands(file_path,destination_path,main_path,textures_copy2,overwrite,pointers_overwritten,debug,True)
        remove_textures = remove_duplicate_commands(file_path,destination_path,main_path,textures_copy,overwrite,pointers_overwritten,debug)

    # Getting list of vertices
    if remove_vertices:
        vertices = get_command_list(destination_path,vertice_regex,first_pointer)
        vertices_copy = copy.deepcopy(vertices)
        remove_vertices = remove_duplicate_commands(file_path,destination_path,main_path,vertices_copy,overwrite,pointers_overwritten,debug)

    # Printing out removing extra results
    if remove_palettes:
        print_list(palettes,"palettes = ")
        print()
        print_list(remove_palettes,"remove palettes = ")

    if remove_textures:
        print_list(textures,"textures = ")
        print()
        # print_list(remove_textures_before,"remove textures before mod = ")
        print_list(remove_textures,"remove textures = ")

    if remove_vertices:
        print_list(vertices,"vertices = ")
        print()
        print_list(remove_vertices,"remove vertices = ")

def delete_data(source_path,destination_path,main_path,delete,overwrite=False,pointers_overwritten=0,debug=False):
    """
    Removes binary data from file based on delete string given, and updates pointers accordingly.

    Args:
        source_path (str): Source file.
        destination_path (str): Output file.
        main_path (str): Main character file.
        delete (str): Hexadecimal offset range to be deleted, ex: '0x80-0x8000'.
        overwrite (bool): Overwrites source_path file.
        pointers_overwritten(int): Count of how many pointers have been overwritten.
        debug (bool): Set to print debug statements.

    Returns:
        None
    """
    # Setting variables
    num_bytes = 4
    first_pointer = find_first_pointer_original_character(source_path)
    if main_path != "":
        first_pointer_main = find_first_pointer_original_character(main_path)
    try:
        # Seperating our delete range
        beginning_range = delete.split("-")[0]
        ending_range = delete.split("-")[1]

        # Checking range
        if int(ending_range,16) >= os.path.getsize(destination_path):
            error_message(f"Ending range '{ending_range}' exceeds file size '{os.path.getsize(destination_path)}', exiting.")
            exit(1)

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
        update_pointer_data(source_path,destination_path,first_pointer,hex_location_section,offset_to_add,num_bytes,pointers_overwritten)
        
        # Updating main character file pointers
        if main_path != "":
            update_main_pointer_data(main_path,main_path,first_pointer_main,hex_location_section,offset_to_add,args.req_file,num_bytes,pointers_overwritten,overwrite=True)

        # Printing pointer debug data
        if debug:
            print(f"hanging_pointers = {hanging_pointers} hanging_pointers_data = {hanging_pointers_data}\nhanging_pointer = {hanging_pointer} new_pointer_location = {"0x"+'{:04x}'.format(int(new_pointer_location,16))}")

        # Redirecting hanging pointer
        # if hanging_pointers_data[:4].upper() != "FFFF":
        write_hex_from_offset(destination_path,hanging_pointer,'{:04x}'.format(int(int(new_pointer_location,16) / 4)))

        # Removing hexadecimal data
        remove_hex_from_range(destination_path,delete)

        # Overwriting if set
        overwrite_file(source_path,destination_path,overwrite)

        # if hanging_pointers_data[:4].upper() == "FFFF":
        #     exit(1)
    except Exception as e:
        error_message(e)
        exit(1)

if __name__ == "__main__":
    # Setting variables
    first_main_pointer = -1
    pointers_overwritten = 0

    # Checking/getting main file info
    args.main_file = check_for_main(args.file,args.main_file,args.no_main)
    first_main_pointer = get_first_pointer_original_character(args.main_file, first_main_pointer,args.debug)

    # Setting up / duplicating necessary files
    source_path, destination_path, file_to_add_path, file_to_add_path_temp, offset_to_add = setup_file_paths(args.file,args.o,args.main_file,args.no_main_backup,args.file_to_add,args.add,args.subtract,args.delete,args.debug,args.overwrite)

    # If we're removing extra data, create a temp file to overwrite to
    destination_path_temp = destination_path + "temp"
    shutil.copy(destination_path,destination_path_temp)
    remove_extra(destination_path_temp,destination_path_temp,args.main_file,True,not args.keep_extra_palettes,not args.keep_extra_textures,not args.keep_extra_vertices,pointers_overwritten,args.debug)
    shutil.copy(destination_path_temp,destination_path)
    os.remove(destination_path_temp)

    # Updating fro file
    update_fro_file(destination_path,args.internal_file_resource_offset)

    # Overwrite if set
    overwrite_file(source_path,destination_path,args.overwrite)