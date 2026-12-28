# Functions for ssb_binary_model files.

# Copyright (C) 2026 Thomas Rader

import os
import binascii
import datetime
import shutil
import re
import traceback
import textwrap
from inspect import currentframe, getframeinfo
from ssb_binary_model_arguments import args

palette_regex = re.compile(r'FD[1][0-8]0000')
texture_regex = re.compile(r'FD[2-9,A-F][0-8]0000')
de_or_df_regex = re.compile(r"D[E,F]0[0,1]0000[0,8]0[0-9,A-F]{6}")
db_regex = re.compile(r'DB0A0000.*')
vertice_regex = re.compile(r'010[0-2][0-9,A-F]0[0,1][0-9,A-F]{9}')
f2_regex = re.compile(r'F2[0-9,A-F]{6}0[0-9,A-F]{7}')
f3_regex = re.compile(r'F3[0-9,A-F]{6}0[0-9,A-F]{7}')
f4_regex = re.compile(r'F4[0-9,A-F]{6}0[0-9,A-F]{7}')
f5_regex = re.compile(r'F5[0-9,A-F]{6}0[0-7][0-9,A-F]{6}')
animation_split_regex = re.compile(r"040000[a-fA-F0-9]{4}000000") # For part material animation ending

def error_message(e,cf=currentframe()):
    try:
        tb_frame = traceback.extract_tb(e.__traceback__)[-1]
        line_no = tb_frame.lineno
    except Exception as tb_frame_e:
        line_no = cf.f_lineno
    print(f'File "{os.path.basename(getframeinfo(cf).filename)}", line {line_no}, caught at line {cf.f_lineno}, An error occurred: \n{e}\n')

def target(hex_code):
    """
    Gives data location of a pointer (last 4 digits multiplied by 4).

    Args:
        hex_code (str): 8 digit hexadecimal pointer with first 4 digits pointing to next pointer, and last 4 digits pointing to data.

    Returns:
        str: Data location of pointer (last 4 digits multiplied by 4).
    """
    # Making sure hex is at least 8 digits
    if len(hex_code) < 8:
        error_message(f"Improper argument {hex_code}, exiting.")
        exit(1)
    return hex(int(hex_code[-4:],16) * 4)
    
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
        error_message(f"Error: Invalid hex location '{offset}' to read from {file_path}")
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
        error_message(f"Error: Invalid hex location '{offset}' to write to {new_file_path}")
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

def remove_hex_from_range(file_path, offset, destination_path=""):
    """
    Removes data from binary file.

    Args:
        new_file_path (str): File to write to.
        offset (str): Which data will be removed as hexadecimal range, ex: '0x10-0x1000'.

    Returns:
        None
    """
    try:
        # Setting variables
        if destination_path == "":
            destination_path = file_path
        if "-" in offset:
            start = int(offset.split("-")[0],16)
            end = int(offset.split("-")[1], 16)
        else:
            error_message(f"Offset not valid: {offset}, needs to be hexadecimal range.")
            return

        # Reading range in file
        with open(file_path, 'rb') as f:
            data = f.read()
        modified_data = data[:start] + data[end:]

        # Writing range to output file
        with open(destination_path, 'wb') as f:
            f.write(modified_data)
    except FileNotFoundError:
        error_message(f"Error: File not found at {file_path}")
    except Exception as e:
        error_message(e)

def overwrite_file(source_path,destination_path,overwrite):
    """
    Overwrites destination_path file.

    Args:
        source_path (str): Source file.
        destination_path (str): Output file.
        overwrite (bool): Argument for if we overwrite or not.

    Returns:
        None
    """
    # Overwriting base file
    if overwrite and source_path != destination_path:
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

def setup_file_paths(file_path,output_path,main_file,no_main_backup,file_to_add_path,add,subtract,delete,debug=False,overwrite=False):
    """
    Sets file paths and offset_to_add while duplicating necessary files before any operations.

    Args:
        file_path (str): Source character file.
        output_path (str): Output file.
        main_file (str): Main file path.
        no_main_backup (bool): Prevents backing up main file.
        file_to_add_path (str): File we're adding (if we are).
        add (str): Hexadecimal value we're adding.
        subtract (str): Hexadecimal value we're subtacting.
        delete (str): Hexadecimal range of data we're deleting, ex: '0x1000-0x9000'.
        debug (bool): Prints debug statements.
        overwrite (bool): Determines if we overwrite our file_path.

    Returns:
        tuple [str,str,str,str,int]:
            - source_path (str): New file_path string.
            - destination_path (str): New output_path string.
            - file_to_add_path (str): New file_to_add_path string.
            - file_to_add_path_temp (str): New file_to_add_path_temp string.
            - offset_to_add (int): Changes depending on file_to_add or add,subtract,delete settings.
    """
    # Setting variables
    file_to_add_path = ""
    file_to_add_path_temp = ""
    offset_to_add = 0

    # Duplicating file
    try:
        # Get the current working directory
        current_directory = os.getcwd()

        # Construct full paths for source and destination
        source_path = os.path.join(current_directory, file_path)
        destination_path = os.path.join(current_directory, output_path)
        if file_to_add_path != "":
            file_to_add_path = os.path.join(current_directory, file_to_add_path)
            file_to_add_path_temp = os.path.join(current_directory, file_to_add_path+"_temp")

            # Getting size of file to add so we can add it to pointer offsets
            offset_to_add = os.path.getsize(file_to_add_path)
        # elif delete != "":
        #     offset_to_add = 4 # setting later
        elif add != "" or subtract != "":
            if add == "":
                offset_to_add = (int(subtract, 16) * -1)
            else:
                offset_to_add = int(add, 16)
        else:
            offset_to_add = 4

        # Setting temp output if we're overwriting
        if file_path == output_path and overwrite == True:
            output_path = output_path+"temp"
            destination_path = os.path.join(current_directory, output_path)

        if file_path == output_path:
            error_message(f"Error: The file '{file_path}' is the same as the output '{output_path}'.")
            exit(1)

        # Deleting output file 
        if os.path.exists(destination_path):
            os.remove(destination_path)

        # Copy the file
        shutil.copy(source_path, destination_path)
        if debug:
            print(f"File '{os.path.basename(file_path)}' copied and renamed to '{os.path.basename(output_path)}' successfully.")

        # Backing up main file
        backup_main_file(main_file,no_main_backup)

        # Checking offset_to_add
        if offset_to_add < 4 and offset_to_add > -4:
            error_message(f"File size of '{file_to_add_path}' or add size '{add}' or subtract size '{subtract}' not adequate, has to at least be 4.")
            exit(1)
        else:
            offset_to_add = int(offset_to_add / 4)
    except FileNotFoundError as e:
        error_message(f"{e}")
        exit(1)
    except Exception as e:
        error_message(e)
        exit(1)
    return source_path, destination_path, file_to_add_path, file_to_add_path_temp, offset_to_add

def get_data(file_path,first_loc="0x00",end_command="DF000000",num_bytes=2,num_bytes_check=-1):
    """
        Returns all part pointers based on first 0000000000000000 seen.
    
        Args:
            file_path (str): Source file.
            first_loc (str): Beginning location where first part pointer is.
            end_command (str): End command (string or regex) that will stop our data retrieval and return what we have (in hex, ex: 'DF000000').
            num_bytes (int): How many bytes to read.
            num_bytes_check (int): Set if end_command is string, if not give max bytes read from regex (length of entire max expression divided by 2).
    
        Returns:
            str: String of data read until end_command (does not include end_command string).
    """
    # Setting variables
    if isinstance(end_command, re.Pattern):
        if num_bytes_check == -1:
            print("Need to enter num_bytes_check in get_data call, exiting.")
            exit(1)
        end_command_size = num_bytes_check
    else:
        if end_command[:2] == "0x" or end_command[:2] == "0X":
            end_command = end_command[2:]
        end_command_size = int(len(end_command) / 2)
    file_size = int(os.path.getsize(file_path))
    data = read_hex_from_offset(file_path, first_loc, num_bytes)
    data_end = read_hex_from_offset(file_path, first_loc, end_command_size) # Use this to make sure we're not at end of part
    data_return = ""

    # Going through until we hit end
    while 1:
        # Setting decimal value to make sure we don't read over file size
        reading_loc_dec = int(first_loc,16)

        print(f"data = {data} data_end = {data_end} end_command = {end_command}")

        # Making sure not at end
        # Checking if the pattern is regex or string
        if isinstance(end_command, re.Pattern):
            if end_command.match(str(data_end).upper()):
                return data_return
        else:
            if data_end.upper() == end_command.upper():
                return data_return
        
        # If at the end of the file, exit.
        if reading_loc_dec >= file_size:
            error_message("Couldn't find end of match for data.")
            return data_return

        # Updating return
        data_return = data_return+data
        
        # Reading next bytes
        first_loc = hex(int(first_loc, 16) + num_bytes)
        data = read_hex_from_offset(file_path, first_loc, num_bytes)
        data_end = read_hex_from_offset(file_path, first_loc, end_command_size)
    return data_return

def get_part_pointers_str(file_path,first_loc="0x00",material=False,end_loc=hex(65535*4)):
    """
        Returns all part pointers as a string based on pointers.
    
        Args:
            file_path (str): Source file.
            first_loc (str): Beginning location where first part pointer is.
            material (bool): If material set this to True.
            end_loc (str): Forced end location to determine end of pointers (set to beginning of low poly for high poly pointers)
    
        Returns:
            str: All part pointers for this set (material/animation) as string (not part data).
    """
    # Setting variables
    num_bytes = 2
    file_size = int(os.path.getsize(file_path))
    data = read_hex_from_offset(file_path, first_loc, num_bytes)
    next_loc = first_loc
    data_return = ""
    all_zero_regex = re.compile(r"\A0+\Z")
    end_loc = int(end_loc,16)

    # Going through until we hit end
    while 1:
        # Setting decimal value to make sure we don't read over file size
        reading_loc_dec = int(next_loc,16)
        
        # If at the end of the file, exit.
        if reading_loc_dec >= file_size:
            error_message("Couldn't find first pointer in original character file, exiting.")
            # return data_return
            return read_hex_from_offset(file_path,first_loc,(int(next_loc,16)+4) - int(first_loc,16))

        # If past our forced end location
        if reading_loc_dec >= end_loc:
            print(f"Hit end of part pointers through location at {end_loc}")
            return read_hex_from_offset(file_path,first_loc,(int(next_loc,16)+4) - int(first_loc,16))

        # Updating return
        # data_return = data_return+data

        # Making sure not at end
        # Checking if any non zero between here and next pointer
        data_between_size = int(data[:4],16) * 4
        data_between_size = data_between_size - int(next_loc,16)
        data_between = read_hex_from_offset(file_path, next_loc, data_between_size)
        # print(f"data = {data} data_between_size = {data_between_size} data_between = {data_between}")
        if len(data_between) < 8:
            error_message(f"Something is wrong with the pointer before {next_loc}, exiting.")
            exit(1)
        elif material and not all_zero_regex.match(data_between[8:]) and data_between[8:] != "":
            # return data_return
            return read_hex_from_offset(file_path,first_loc,(int(next_loc,16)+4) - int(first_loc,16))
        elif not material and data_between_size != 4:
            # return data_return
            return read_hex_from_offset(file_path,first_loc,(int(next_loc,16)+4) - int(first_loc,16))
        
        # Reading next pointer
        next_loc = hex(int(data[:4],16) * 4)
        data = read_hex_from_offset(file_path, next_loc, num_bytes)
    return data_return

# Finds pattern in a f3dex model file and returns it and its location in the file
def find_pattern(file_path, reading_loc="0x0", pattern="", break_on_df=False, ending_pattern="", num_bytes_command=8, num_bytes_read=4):
    """
    Finds pattern location in f3dex model file.

    Args:
        file_path (str): Source file.
        reading_loc (str): Where to start looking (can be regex).
        pattern (str): What we're looking for.
        break_on_df (bool): Breaks on any DF command seen when set.
        ending_pattern (str): Command to force stop (can be regex).
        num_bytes_command (int): Number of bytes to read for the full command (for regex set max amount).
        num_bytes_read (int): How many bytes you want to read at a time (should be 4 or 8, but set if you know what to parse for).

    Returns:
        str,str: Hex location of pattern command; Data up to pattern, returns -1 if nothing found.
    """
    # Setting variables
    file_size = int(os.path.getsize(file_path))
    reading_loc_hex = hex(int(reading_loc, 16))
    data = read_hex_from_offset(file_path, reading_loc_hex, 8)
    data_full = read_hex_from_offset(file_path, reading_loc_hex, num_bytes_command)

    while 1:
        # Setting decimal value to make sure we don't read over file size
        reading_loc_dec = int(reading_loc_hex,16)

        # Debug statement showing pattern data
        # if args.debug:
        #     print(f"{reading_loc_hex}: data = {data} pattern = {pattern} data_full = {data_full}")

        # Checking if the pattern is regex or string
        if isinstance(pattern, re.Pattern):
            # Checking if pattern matches
            if pattern.match(str(data_full).upper()):
                # Checking if DF is not final DF command
                if str(data).upper() == "DF00000000000000":
                    if reading_loc_dec+num_bytes_read+1 <= file_size:
                        return reading_loc_hex,"DF00000000000000"
                return hex(int(reading_loc_hex, 16)), str(data_full).upper()
            # Checking if the ending_pattern is regex or string
            if isinstance(ending_pattern, re.Pattern):
                # Checking if end_pattern matches
                if ending_pattern.match(str(data_full).upper()):
                    return reading_loc_hex, -1
            else:
                if str(data_full).upper() == ending_pattern.upper():
                    return reading_loc_hex, -1
        else:
            # Checking if pattern matches
            if str(data_full).upper() == pattern.upper():
                # Checking if DF is not final DF command
                if str(data).upper() == "DF00000000000000":
                    if reading_loc_dec+num_bytes_read+1 <= file_size:
                        return reading_loc_hex,"DF00000000000000"
                return hex(int(reading_loc_hex, 16)), str(data_full).upper()
            # Checking if the ending_pattern is regex or string
            if isinstance(ending_pattern, re.Pattern):
                # Checking if end_pattern matches
                if ending_pattern.match(str(data_full).upper()):
                    return reading_loc_hex, -1
            else:
                if str(data_full).upper() == ending_pattern.upper():
                    return reading_loc_hex, -1

        # Always break on df if set
        if break_on_df:
            if str(data).upper() == "DF00000000000000":
                return hex(int(reading_loc_hex, 16)), str(data_full).upper()

        # No more to read, exiting
        if reading_loc_dec >= file_size:
            print("Couldn't find indexes, exiting.")
            return reading_loc_hex, -1

        # Reading next 8 bytes
        reading_loc = hex(int(reading_loc, 16) + num_bytes_read)
        reading_loc_hex = hex(int(reading_loc,16))
        data = read_hex_from_offset(file_path, reading_loc_hex, 8)
        data_full = read_hex_from_offset(file_path, reading_loc_hex, num_bytes_command)
    return -1

# Finds first pointer based on first non zero data in file (used for full pointer conversion on original character file)
def find_first_pointer_original_character(file_path):
    """
    Finds first pointer location in f3dex model file by looking for first non zero data.

    Args:
        file_path (str): Source file.

    Returns:
        int: Location of first pointer; returns -1 if nothing found.
    """
    # Setting variables
    reading_loc = "0x00"
    file_size = int(os.path.getsize(file_path))
    reading_loc_hex = hex(int(reading_loc, 16))
    data = read_hex_from_offset(file_path, reading_loc_hex, 2)
    # Determining index values
    while 1:
        # Setting decimal value to make sure we don't read over file size
        reading_loc_dec = int(reading_loc_hex,16)
        
        # Checking for first pointer command
        if (str(data).upper() != "0000"):
            return hex(int(reading_loc_hex, 16))
        
        # If at the end of the file, exit.
        if reading_loc_dec >= file_size:
            error_message("Couldn't find first pointer in original character file, exiting.")
            return -1
        
        # Reading next 8 bytes
        reading_loc = hex(int(reading_loc, 16) + 8)
        reading_loc_hex = hex(int(reading_loc,16))
        data = read_hex_from_offset(file_path, reading_loc_hex, 8)
    return -1

# Returns last pointer by following first non zero byte which is presumed to be a pointer
def find_last_pointer_original_character(file_path,ending_loc="0xFFFFFFFF",beginning_loc="0xFFFFFFFF"):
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

        # Checking for error
        if next_location == "0x0":
            error_message(f"Location {next_location} not right, data = {data}")
            exit(1)
    return -1

def get_last_pointer_info(source_path):
    """
    Returns information about last pointer along with size of file to update hanging pointers with.

    Args:
        source_path (str): Source file.

    Returns:
        str: Size of file in hexadecimal (for appending data)
        str: Last pointer location in file (to update hanging pointer)
        str: What the last pointer is (to update hanging pointer)
    """
    end_of_file_hex = hex(os.path.getsize(source_path))
    last_pointer_eof = find_last_pointer_original_character(source_path)
    last_pointer_eof_read = read_hex_from_offset(source_path,last_pointer_eof,4)
    return end_of_file_hex,last_pointer_eof,last_pointer_eof_read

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

def backup_main_file(main_file,no_main_backup):
    """
    Backs up main file with datetime timestamp.

    Args:
        main_file (str): Main file.
        no_main_backup (bool): Argument to decide if we backup main or not.

    Returns:
        None
    """
    # Backing up main file
    if main_file != "" and not no_main_backup:
        backup_file = os.path.splitext(main_file)[0]+datetime.datetime.now().strftime("%Y%m%d_%H%M%S_%f")+".bak"
        if not os.path.isfile(backup_file):
            shutil.copy(main_file,backup_file)

def update_fro_file(destination_path, ifro):
    """
    Overwrites fro (internal file resource offset) file for current character with what should be set in args.

    Args:
        destination_path (str): Output path.
        ifro (str): Internal file resource offset (in hexadecimal).

    Returns:
        None
    """
    # Checking arguments
    if destination_path == "" or ifro == "":
        error_message(f"Source file ({destination_path}) or ifro ({ifro}) not set in update_fro_file, exiting.")
        exit(1)

    # Checking for fro file
    ifro = args.internal_file_resource_offset
    fro_file_path = os.path.splitext(destination_path)[0] + ".fro"
    try:
        # Throw error if fro file doesn't exist
        if not os.path.isfile(fro_file_path):
            error_message(f"WARNING!!!\nWARNING!!!\nWARNING!!!\nCreating fro file {fro_file_path} with internal file resource offset of {ifro}; WHEN ONE SHOULD HAVE ALREADY BEEN CREATED!\nMake sure this internal file resource offset matches what is used in the incremental.csv file or SSBFileInject.csv or anything that would use this offset.")
            input("Press Enter after reading the WARNING...")
        else:
            # Reading current fro file
            with open(fro_file_path, 'r') as file:
                ifro = file.readline()

        # Writing ifro to fro file
        with open(fro_file_path, 'w') as file:
            file.write(args.internal_file_resource_offset)

        # Checking if fro has changed
        if ifro != args.internal_file_resource_offset:
            error_message(f"WARNING!!!\nWARNING!!!\nWARNING!!!\nInternal file resource offset has changed from ({ifro}) to ({args.internal_file_resource_offset}).\nMake sure to update the internal file resource in the incremental.csv file or SSBFileInject.csv or anything that would use this offset.")
            input("Press Enter after reading the WARNING...")
    except Exception as e:
        error_message(e)

def get_part_pointer_append_location(source_file,part_number,part_index,images_list,first_part_loc="0x08",material=True):
    """
    Finds location to append part to based on part number and index and reading 4 bytes at a time.

    Args:
        source_file (str): Character file to add part data to.
        part_number (int): Part number we're adding to.
        part_index (int): Index we're adding to (-1 for last index in part).
        images_list (list of int): Image list that has how many images each part has.
        first_part_loc (str): Location of where to start looking in hexadecimal.
        material (bool): If material we'll add 4 between image parts for 00000000.

    Returns:
        str: Location of where to append part pointer in hexadecimal.
    """
    # Setting variables
    first_part_loc = int(first_part_loc,16)

    # Go through string and add amount to find our part number location
    for part_pointer_iter,part_pointer in enumerate(images_list):
        if part_pointer_iter >= part_number:
            break
        first_part_loc = first_part_loc + (images_list[part_pointer_iter] * 4)
    if part_index == -1:
        first_part_loc = first_part_loc + (images_list[part_number] * 4) # 4 for length of pointer
    else:
        first_part_loc = first_part_loc + (part_index * 4) # 4 for length of pointer

    if material:
        first_part_loc = first_part_loc + (part_number * 4) # for 00000000 between parts

    if first_part_loc % 4 != 0:
        error_message(f"Part number location not divisible by 4, part_number_loc = {first_part_loc}. Exiting.")
        exit(1)

    return hex(first_part_loc)

def get_common_parts(source_file,main_file,attribute_offset,low_poly=False):
    """
    Uses main file and attribute offset to find material and animation script pointers.

    Args:
        file_path (str): Character file (not the main file).
        main_file (str): Main file path.
        attribute_offset (str): Offset to attribute data in main file, refer to ssb_binary_model_attribute_offsets.py
        low_poly (bool): Set True if low poly info wanted.

    Returns:
        tuple[str,str,str,str,str,str,str,str]:
            - material_pointers (str): Where the pointers reside that point to the material data (in hexadecimal).
            - material_pointers_str (str): All material pointers as a string (in hexadecimal).
            - material_data (str): Entire material data from original block as a string.
            - animation_pointers (str): Where the pointers reside that point to the animation data (in hexadecimal).
            - animation_pointers_str (str): All animation pointers as a string (in hexadecimal).
            - animation_data (str): Entire animation data from original block as a string.
            - high_poly_pointer (str): Where the high poly model begins.
            - low_poly_pointer (str): Where the low poly model begins.
    
    TODO:
        - Get low poly material/animation pointers
    """
    # Setting variables
    lp_pad = 0
    material_loc = "0x0"

    # If low poly we add 0x10 to retrieve low poly data
    if low_poly:
        lp_pad = 16

    # Adding 0x2D4 to find our common parts table to find our animation script table
    common_parts_table = hex(int(attribute_offset,16) + int("0x2D4",16))                                # Adding 0x2D4
    common_parts_table = hex(int(read_hex_from_offset(main_file,common_parts_table,4)[-4:],16) * 4)     # Getting second pointer and multiplying by 4, then reading that in main
    animation_parts_table = read_hex_from_offset(main_file,hex(int(common_parts_table,16)+8+lp_pad),4)  # Adding 8 to go to script table pointers in character file
    animation_parts_table = hex(int(animation_parts_table[-4:],16) * 4)                                 # Getting second pointer and multiplying by 4 (points to animation pointers in character file)
    non_zero_regex = re.compile(r"^(?!00000000$)[a-fA-F0-9]{8}$")                                       # Anything that isn't 00000000

    # Using script table pointers from main to find animation data in character file
    animation_pointers = find_pattern(source_file,animation_parts_table,non_zero_regex,num_bytes_read=4,num_bytes_command=4) # Going through and getting next non zero byte which points to our animation script pointers
    animation_pointers = hex(int(animation_pointers[1][-4:],16) * 4)                                    # Getting second pointer and multiplying by 4
    animation_pointer = hex(int(read_hex_from_offset(source_file,animation_pointers,4)[-4:],16) * 4)    # Location of animation script
    animation_script_length = int(animation_pointers,16) - int(animation_pointer,16)                    # Getting length for entire animation data
    animation_data = read_hex_from_offset(source_file,animation_pointer,animation_script_length)        # Ripping entire animation data
    
    # Getting high/low poly pointer locations
    hp_pointer = read_hex_from_offset(main_file,hex(int(common_parts_table,16) + 4),4)
    hp_pointer = hex(int(hp_pointer[-4:],16) * 4)
    lp_pointer = read_hex_from_offset(main_file,hex(int(common_parts_table,16) + int("0x14",16)),4)
    lp_pointer = hex(int(lp_pointer[-4:],16) * 4)

    if low_poly:
        material_loc = lp_pointer
    else:
        material_loc = hp_pointer

    # Getting material pointers
    material_pointers = find_pattern(source_file,material_loc,non_zero_regex,num_bytes_read=4,num_bytes_command=4) # Finding first non zero byte as our pointer to material pointers
    material_pointers = hex(int(material_pointers[1][-4:],16) * 4)                                      # Pointer to first material part pointer
    material_pointer = hex(int(read_hex_from_offset(source_file,material_pointers,4)[-4:],16) * 4)      # Location of material script
    material_script_length = int(material_pointers,16) - int(material_pointer,16)                       # Getting length for entire material data
    material_data = read_hex_from_offset(source_file,material_pointer,material_script_length)           # Ripping entire material data

    # Getting material/animation pointer strings
    material_pointers_str = get_part_pointers_str(source_file,material_pointers,True)
    material_pointers_str_trim = material_pointers_str.replace("00000000","")

    # Making sure lp pointer and hp pointer aren't the same so we get the full animation pointer string
    if lp_pointer != hp_pointer:
        animation_pointers_str = get_part_pointers_str(source_file,animation_pointers,False,lp_pointer)
    else:
        animation_pointers_str = get_part_pointers_str(source_file,animation_pointers,False)
    if low_poly:
        animation_pointers_str = get_part_pointers_str(source_file,animation_pointers,False)

    # Checking if material and animation match
    if len(material_pointers_str_trim) != len(animation_pointers_str):
        error_message(f"Something is wrong with finding the material/animation pointers\nMaterial pointers = {material_pointers_str_trim}\nAnimation pointers = {animation_pointers_str}\nThey should be same length but are not, exiting.")
        exit(1)

    # Debug statement
    if args.debug:
        print(f"material ({material_pointers}) = {material_pointers_str}\nanimation ({animation_pointers}) = {animation_pointers_str}")

    return material_pointers,material_pointers_str,material_data,animation_pointers,animation_pointers_str,animation_data,hp_pointer,lp_pointer

def create_images_list(material_pointers_str):
    """
    Creates list with how many images each part has.

    Args:
        material_pointers_str (str): Entire material pointers as a string.

    Returns:
        images_amount_list (list of int): How many images each part has in a list.
    """
    # Getting how many images are in every part
    images_amount_list = []
    # material_split_regex = r'0{8,12}(?!.*0{8})'

    # Splitting material pointers
    material_pointers_split = []
    material_pointers_iter = 0
    for i in range(0, len(material_pointers_str),8):
        chunk = material_pointers_str[i : i + 8]
        if chunk == "00000000":
            material_pointers_iter = material_pointers_iter + 1
            continue
        elif len(material_pointers_split) <= material_pointers_iter:
            material_pointers_split.append(chunk)
        else:
            material_pointers_split[material_pointers_iter] = material_pointers_split[material_pointers_iter] + chunk

    # Populating images list
    for material_iter,material_point in enumerate(material_pointers_split):
        # Since each image has a pointer in each part, we can divide by 8 since a pointer has 8 characters
        material_amount = int(len(material_point)/8)
        images_amount_list.append(material_amount)

        # Debug statement for how many images each part has
        if args.debug:
            print(f"Material {material_iter} has {material_amount} images, material pointer data = {material_point}")
    return images_amount_list

def create_parts_list(destination_path,part_full_info_list,material_pointers_str,animation_pointers_str,low_poly=False):
    """
    Creates a parts list from material/animation pointer strings.

    Args:
        destination_path (str): Destination path.
        part_full_info_list (list of list): Part list with material pointer, animation pointer, material data and animation data
            -material_pointers_str (str): Material pointer (pointing to data).
            -animation_pointers_str (str): Animation pointer (pointing to data).
            -material_data (str): Entire material data.
            -animation_data (str): Entire animation data.
            -part_desc (list of bool): Prim,diff,palette,array (taken from 0x30 in part)
            -low_poly (bool): True if low poly part.
            -part_number (str): Which part number this belongs to.
        material_pointers_str (str): Entire material pointers str.
        animation_pointers_str (str): Entire animation pointers str.
        low_poly (bool): Set True if parts are low poly.

    Returns:
        part_full_info_list (list of list): Part list with material pointer, animation pointer, material data and animation data
            -material_pointers_str (str): Material pointer (pointing to data).
            -animation_pointers_str (str): Animation pointer (pointing to data).
            -material_data (str): Entire material data.
            -animation_data (str): Entire animation data.
            -part_desc (list of bool): Prim,diff,palette,array (taken from 0x30 in part)
            -low_poly (bool): True if low poly part.
            -part_number (str): Which part number this belongs to.
    """
    # Splitting common parts into lists
    material_pointers_str_trim = material_pointers_str.replace("00000000","")
    material_pointers_str_split = [material_pointers_str_trim[ptr_str:ptr_str+8] for ptr_str in range(0, len(material_pointers_str_trim), 8)]
    animation_pointers_str_split = [animation_pointers_str[ptr_str:ptr_str+8] for ptr_str in range(0, len(animation_pointers_str), 8)]

    # Debug statement for material/animation pointers
    if args.debug:
        print(f"material_pointers_str = {material_pointers_str} animation_pointers_str = {animation_pointers_str}\n")

    # Getting how many images are in every part
    images_amount_list = create_images_list(material_pointers_str)
    image_iter = 0
    image_track = 1
    
    # Creating parts list
    for ptr_iter,ptr_str in enumerate(material_pointers_str_split):
        part_full_info_list_ele = []
        part_full_info_list_ele.append(target(material_pointers_str_split[ptr_iter]))   # material pointer
        part_full_info_list_ele.append(target(animation_pointers_str_split[ptr_iter]))  # animation pointer
        part_full_info_list_ele.append(read_hex_from_offset(destination_path,target(material_pointers_str_split[ptr_iter]),int("0x78",16))) # material data
        anim_amount = find_pattern(destination_path,target(animation_pointers_str_split[ptr_iter]),animation_split_regex)                   # animation data amount to find animation data with
        part_full_info_list_ele.append(read_hex_from_offset(destination_path,target(animation_pointers_str_split[ptr_iter]),int(anim_amount[0],16)-int(target(animation_pointers_str_split[ptr_iter]),16)+8)) # animation data

        # Getting part info
        part_description = read_hex_from_offset(destination_path,target(material_pointers_str_split[ptr_iter]),int("0x78",16))[96:100] # 0x30-0x34 in part for command info
        part_info_desc = part_desc_bit_mask(part_description)
        part_full_info_list_ele.append(part_info_desc)
        part_full_info_list_ele.append(low_poly)
        part_full_info_list_ele.append(str(image_iter)+"-"+str(image_track-1))

        # Advancing image list
        if image_track >= images_amount_list[image_iter]:
            image_track = 1
            image_iter = image_iter + 1
        else:
            image_track = image_track + 1

        part_full_info_list.append(part_full_info_list_ele)
    return part_full_info_list

def populate_palette_array_pointer_info(destination_path,beginning_pointer,array_pointer_amount,palette=True):
    """
    Gets size of palette/array data from a part and populates a list of pointer zeros
    (list same size as amount of pointers for array/palette with either 0 or 1, 0 if pointers are 00000000, 1 if anything else).

    Args:
        destination_path (str): Destination path.
        beginning_pointer (str): Beginning location of pointers for array/palette (from where part material data points).
        array_pointer_amount (int): Total amount of pointers for this array/palette
        palette (bool): Set true if palette, false if array

    Returns:
        tuple[list of int,int,int,int]:
            - array_zero_count (list of int): List of 0s or 1s, 0 if palette/array pointer is 00000000, 1 if palette/array pointer is anything else.
            - array_amount (int): How many pointers aren't 00000000.
            - array_size_amount (int): How many bytes the entire palette/array is.
            - array_data_size (int): Size of each array texture (0 if palette).
    """
    # Setting variables
    array_zero_count = []
    array_amount = array_pointer_amount
    array_data_size = 0
    array_size_amount = 0

    # Going through array indexes
    array_indexes = read_hex_from_offset(destination_path,hex(int(beginning_pointer,16)*4),array_pointer_amount*4)
    array_indexes_split = [array_indexes[arr_str:arr_str+8] for arr_str in range(0, len(array_indexes), 8)]
    for array_index in array_indexes_split:
        if array_index[-4:] == "0000":
            array_amount = array_amount-1
            array_zero_count.append(0)
            continue
        array_zero_count.append(1)

        # Adding 0x0028 if palette, adding size of texture if array
        if palette:
            array_size_amount = array_size_amount + int("0x0028",16)
        else:
            array_data = find_pattern(destination_path,target(array_index),"0000000000000000")[0]
            array_data_size = int(array_data,16)-int(target(array_index),16)
            array_size_amount = array_size_amount + array_data_size + 8 # 8 for 0000000000000000 at end of images
    return array_zero_count,array_amount,array_size_amount,array_data_size

def part_desc_bit_mask(bits):
    """
    Finds information about a part from the bitmask description (array,palette,prim,diff).

    Args:
        bits (str): Bits ripped from part description (should be 4 hexadecimal).

    Returns:
        tuple[bool,bool,bool,bool]:
            - prim (bool): If the part has primitive coloring.
            - diff (bool): If the part has diffused coloring.
            - palette (bool): If the part has palette arrays.
            - array (bool): If the part has texture arrays.
    """
    bits = int(bits,16)
    prim = bool(0x0200 & bits)
    diff = bool(0x3000 | bits) # | for either light 1 or 2
    palette = bool(0x0004 & bits)
    array = bool(0x0001 & bits)

    # print(f"bits = {hex(bits)} output = {prim,diff,palette,array}")

    return prim,diff,palette,array

def count_costumes(anim_data):
    """
    Finds how many costumes there are from animation script data (from part pointers).

    Args:
        anim_data (str): Animation script data from part pointers in character file (in hexadecimal).

    Returns:
        (int): How many costumes there are in the animation script data.
    """
    cost_reg = re.compile(r"2[4,6]0[0,C][0,8]00[0,1]")
    cost_count = len(cost_reg.findall(anim_data.upper()))
    if cost_count == 0:
        cost_reg = re.compile(r"1[5,7]00000[0,1]") # maybe 14 as well?
        cost_count = len(cost_reg.findall(anim_data.upper()))
    return cost_count

def pad_part_color_values(color_value,color_value_amount,costume_amount):
    """
    Pads prim/diff color values given from argument by making sure it fits the costume amount of the character,
    and filling any empty space with either the first color given, or with 0s if more than 1 costumes worth of
    data is already given.
    (for a primitive color 888888FF will be padded with 888888FFs; while 777777FF7 will be padded with 0s)

    Args:
        color_value (str): String to add to.
        color_value_amount (str): How long the command is (prim = 8; diff = 16).
        costume_amount (str): How many costumes there are.

    Returns:
        (str): Returns properly padded part color string.
    """
    # If only 2 values entered for lights, then use them for all costumes
    if len(color_value) <= color_value_amount:
        color_value = color_value.ljust(color_value_amount,'0')
        color_value = ljust_str(color_value,costume_amount * color_value_amount,color_value)
    # If more than 2 values, fill rest of space with 0s
    elif len(color_value) < costume_amount * color_value_amount:
        color_value = color_value.ljust(costume_amount * color_value_amount,'0')
    return color_value

def ljust_str(data,length,fill="0"):
    """
    Fills end of string with replace value until length is met

    Args:
        data (str): String to add to.
        length (str): How long you want the string to be.
        fill (str): What to fill the end of the string with (can be a str).

    Returns:
        (str): Returns string given filled to length with what you want to fill with.
    """
    # Making sure length isn't shorter than string and fill is set
    if len(data) >= length or not fill:
        return data

    amount = length - len(data)
    padding = (fill * ((amount // len(fill)) + 1))[:amount]
    return data + padding

def part_type_weighted_list(part_full_info_list,prim_value,diff_value,palette_value,array_value):
    """
    Finds part by using what type values are set to find which part most likely matches it with a weighted list.

    Args:
        part_full_info_list (list of str,str,str,str,tuple[bool,bool,bool,bool],bool,str): 
            - material_pointer (str): Part pointer for associated material.
            - animation_pointer (str): Part pointer for associated animation.
            - material_data (str): Part material data.
            - animation_data (str): Part animation data.
            - type (tuple): 
                - prim_set (bool): If prim is set in argument.
                - diff_set (bool): If diff is set in argument.
                - palette_set (bool): If palette is set in argument.
                - array_set (bool): If array is set in argument.
            - low_poly (bool): Set if low poly parts.
            - part_number (str): Part number and index.
        prim_value (str): Value of primitive data in argument (in hexadecimal).
        diff_value (str): Value of diff data in argument (in hexadecimal).
        palette_value (str): Value of palette data in argument (in hexadecimal).
        array_value (str): Value of array data in argument (in hexadecimal).

    Returns:
        (list of str,str,tuple[bool,bool,bool,bool]):
            - material_data (str): Material data from associated part.
            - anim_data (str): Animation data from associated part.
            - type (tuple): 
                - prim_set (bool): Prim setting from new part.
                - diff_set (bool): Diff setting from new part.
                - palette_set (bool): Palette setting from new part.
                - array_set (bool): Array setting from new part.
    """
    # Setting variables
    type = [prim_value,diff_value,palette_value,array_value]
    type_arg = [prim_value,diff_value,palette_value,array_value]
    type_score = -1
    type_material = ""
    type_anim = ""

    # Determing type based on types available and using a weighted list where importance goes array,palette,prim,diff
    for types in part_full_info_list:
        type_part = types[4]
        type_score_check = 0
        if type_arg[0] == type_part[0]: # if prim matches
            type_score_check = type_score_check + 1
            if type_arg[0]: # if true add 2
                type_score_check = type_score_check + 2
        if type_arg[1] == type_part[1]: # if lighting matches
            type_score_check = type_score_check + 1
        if type_arg[2] == type_part[2]: # if palette matches
            type_score_check = type_score_check + 3
        if type_arg[3] == type_part[3]: # if array matches
            type_score_check = type_score_check + 6
        if type_score_check > type_score:
            type_score = type_score_check
            type = list(type_part)
            type_material = types[2] # material data
            type_anim = types[3] # anim data
    return type_material, type_anim, type

def replace_cost_anim(anim_data,prim_replace,diff_replace):
    """
    Replaces animation script data with new colors.

    Args:
        anim_data (str): Animation script data from part pointers in character file (in hexadecimal).
        prim_replace (str): Primitive colors to replace with (in hexadecimal).
        diff_replace (str): Two values for diffusion to replace with (in hexadecimal).

    Returns:
        (str): Animation data with costumes replaced.

    TODO:
        - Make sure other colors (like environment or blend) don't come before lights 1 & 2, and if they do,
        then check for them and increment anim_progress if they're in the anim_data_s beginning command.
        (should also let user give input if environment/blend colors are present in smash parts)
    """
    # Setting variables
    anim_data = anim_data.upper()
    cost_reg = re.compile(r"2[4,6]0[0,C][0,8]00[0,1]")
    cost_count = len(cost_reg.findall(anim_data))
    cost_reg = re.compile(r"(?=2[4,6]0[0,C][0,8]00[0,1])")

    # Checking for errors
    if cost_count == 0:
        error_message(f"Can't replace in {anim_data}, this got set with palette/prim/diff when it doesn't match, something is wrong with argument formatting and finding parts. Exiting.")
        exit(1)
    costume_amount = count_costumes(anim_data)
    if len(prim_replace) % costume_amount != 0:
        error_message(f"Costume data to replace with ({prim_replace}) is not divisible by costume amount ({costume_amount}). Exiting")
        exit(1)

    # Splitting arguments
    if prim_replace != "":
        prim_replace_split = [prim_replace[i:i + 8] for i in range(0, len(prim_replace), 8)]
    if diff_replace != "":
        diff_replace_split = [diff_replace[i:i + 16] for i in range(0, len(diff_replace), 16)]
    anim_data_split = cost_reg.split(anim_data)

    # Making sure our splits are equal in length
    if (prim_replace != "" and len(prim_replace_split)+1 != len(anim_data_split)) or (diff_replace != "" and len(diff_replace_split)+1 != len(anim_data_split)):
        error_message(f"Splitting arguments don't match in length: prim_replace_split = {prim_replace_split}\ndiff_replace_split = {diff_replace_split}\nanim_data_split = {anim_data_split}\nExiting.")
        exit(1)

    # Inserting argument replacements in order
    # Making sure command flag is set, ex: 260C0000 = light color 1, light color 2, with no prim color
    # Beginning of every anim_data_s has command ^
    anim_data = anim_data_split[0]
    for anim_data_iter,anim_data_s in enumerate(anim_data_split[1:]):
        anim_progress = 8                   # we have to add in order prim, diff, and so on; so we use this to keep track of what's there/added
        if int(anim_data_s[4:6],16) >= 8:   # if command has the flag set for prim
            if prim_replace != "":          # making sure we're replacing the prim coloring
                anim_data_s = anim_data_s[:anim_progress]+prim_replace_split[anim_data_iter]+anim_data_s[anim_progress+8:]
            anim_progress = anim_progress + 8
        if int(anim_data_s[2:4],16) >= 4:   # if command has the flag set for light color 1
            if diff_replace != "":          # making sure we're replacing the diff coloring
                anim_data_s = anim_data_s[:anim_progress]+diff_replace_split[anim_data_iter][:8]+anim_data_s[anim_progress+8:]
            anim_progress = anim_progress + 8
        if int(anim_data_s[2:4],16) >= 8:   # if command has the flag set for light color 2
            if diff_replace != "":          # making sure we're replacing the diff coloring
                anim_data_s = anim_data_s[:anim_progress]+diff_replace_split[anim_data_iter][8:]+anim_data_s[anim_progress+8:]
            anim_progress = anim_progress + 8
        anim_data = anim_data+anim_data_s
    return anim_data

def list_parts(full_list):
    """
    Coherently lists part image data for a character file.

    Args:
        full_list (list of str,str,str,str,tuple[bool,bool,bool,bool],bool): All part data needed.
            - material_pointer (str): The pointer that points to the material data in the material_data argument.
            - animation_pointer (str): The pointer that points to the animation data in the animation_data argument.
            - material_data (str): Material part data.
            - animation_data (str): Animation part data.
            - type (tuple of bool,bool,bool,bool): If the part has coloring/lighting/arrays
                - prim (bool): Set true if the part has primitive coloring.
                - diff (bool): Set true if the part has lighting.
                - palette (bool): Set true if the part has palette coloring.
                - array (bool): Set true if the part has texture arrays.
            - low_poly (bool): Set true if the part is low poly.
            - part_number (int): Which part this image belongs to.

    Returns:
        str: Table of part data.
    """
    for list_iter,part in enumerate(full_list):
        type = ""
        low_poly_str = "High poly part "+str(part[6])
        if part[5]:
            low_poly_str = "Low poly part "+str(part[6])
        if part[4][0]:
            type = type+"primitive, "
        if part[4][1]:
            type = type+"lighting, "
        if part[4][2]:
            type = type+"palette, "
        if part[4][3]:
            type = type+"array, "
        print(f"{low_poly_str}, image #{list_iter+1} ({type[:len(type)-2]}):\n\tMaterial at ({part[0]}):\n{textwrap.fill(part[2], width=32, initial_indent="\t\t", subsequent_indent="\t\t")}\n\tAnimation at ({part[1]}):\n{textwrap.fill(part[3], width=32, initial_indent="\t\t", subsequent_indent="\t\t")}")
        # print(f"Part {list_iter}:\n\tMaterial at ({part[0]}):\n{textwrap.fill(part[2], width=32)}\n\tAnimation at ({part[1]}):\n{textwrap.fill(part[3], width=32)}\n")

    return full_list

def pad_file(source_file, pad):
    """
    Pads file with string given if file isn't divisible by the strings length.

    Args:
        file_path (str): Source file.
        pad (str): String to pad file with.

    Returns:
        None
    """
    end_of_file_hex = os.path.getsize(source_file)
    if end_of_file_hex % len(pad) != 0:
        append_hex_from_offset(source_file,hex(end_of_file_hex),bytes.fromhex(pad))

def add_palette_array_pointers(destination_path,array_amount,zero_list,iterative_amount,data_offset,data_padding_buffer):
    """
    Adds pointers to array/palette data to the file (needed for the part material).

    Args:
        destination_path (str): Output file.
        array_amount (str): Total amount of array/palette pointers to add (including 00000000).
        zero_list (list of int): List of 0,1 to signify which array/palette pointers are 00000000s to copy exactly.
        iterative_amount (int): Amount in between each data piece (texture or palette size + padding)
        data_offset (int): Offset for data (if palette and array, you need to add palette amount for the array pointers because we add palette first; and for palette you need to add the array pointer amount to have pointers point past that since we add all the pointers at once).
        data_padding_buffer (int): Padding buffer offset (1 if we have odd amount of pointers we're adding so the rest of the file is spaced properly).

    Returns:
        None
    """
    # Setting variables
    iter_track = 0 # use this to know if we've passed 00000000 and use lists appropriately

    # Getting last pointer info
    end_of_file_hex, last_pointer_eof, last_pointer_eof_read = get_last_pointer_info(destination_path)
    # Updating hanging pointer
    write_hex_from_offset(destination_path,last_pointer_eof,'{:04x}'.format(int(int(end_of_file_hex,16)/4))+last_pointer_eof_read[-4:])

    # Going through all pointers we're adding
    for iter_cost in range(array_amount): # array amount
        end_of_file_hex_u = hex(os.path.getsize(destination_path))
        next_zero_amount = 0

        if zero_list[iter_cost] == 0: # This array is 00000000
            append_hex_from_offset(destination_path,end_of_file_hex_u,bytes.fromhex("00000000"))
            continue

        # Going through rest of pointer list and making sure at least one value is set, otherwise we need to change hanging pointer
        last_pointer_bool = True
        for i in range(iter_cost+1,len(zero_list)):
            if zero_list[i] == 1:
                last_pointer_bool = False
                break
            else:
                next_zero_amount = next_zero_amount + 4

        # Calculating pointer amounts
        next_pointer_w = '{:04x}'.format(int((int(end_of_file_hex,16) + (4*iter_cost) + next_zero_amount + 4)/4))
        next_data_w = '{:04x}'.format(int(((int(end_of_file_hex,16) + (4*array_amount) + data_offset + (iterative_amount*iter_track)))/4) + data_padding_buffer) # end_of_file + all array pointers + palette size + (size of texture + spacing) * iter + padding buffer

        # If we're at last costume update pointer to point to last pointer instead of after end of file
        if iter_cost >= array_amount-1 or last_pointer_bool:
            next_pointer_w = last_pointer_eof_read[:4]

        # Debug pointer statement
        if args.debug:
            print(f"Writing pointer {next_pointer_w}{next_data_w}")

        # Appending data
        append_hex_from_offset(destination_path,end_of_file_hex_u,bytes.fromhex(next_pointer_w+next_data_w))
        iter_track = iter_track + 1

def check_for_main(file_path,main_file,no_main):
    """
    Checks if main file is set, and will prompt user with possible candidates if not to set it with.

    Args:
        file_path (str): Character file (not the main file).
        main_file (str): Main file path.
        no_main (bool): Skips this prompt if set.

    Returns:
        str: Main file path to update main_file with, if none returns "".
    """
    if not no_main and main_file == "":
        main_candidates = search_for_main(file_path)
        response = "N"
        print("-no_main isn't set and no -main_file given, if updating a character file it's important to update main pointers too.")
        if main_candidates:
            print("Here are some possible candidates to use for the main file:")
            main_num = 0
            for main_files in main_candidates:
                print(f"{main_num}: {main_files}")
                main_num = main_num + 1
            print("Enter the leftmost number to use the corresponding file or\nEnter Y to continue without main or\nEnter C to cancel.")
            response = input()
            if response.isdigit():
                if int(response) >= len(main_candidates) or int(response) < 0:
                    error_message(f"Response ({response}) isn't valid, please try again.")
                    exit(1)
                else:
                    return main_candidates[int(response)]
            elif response.upper() != "Y":
                exit(0)
        else:
            print("Would you like to continue without a main character file? Enter Y/N")
            response = input()
            if response.upper() != "Y":
                exit(0)
    return main_file

def get_first_pointer_original_character(file_path, first_pointer, debug):
    """
    Returns first pointer in file through first non zero.

    Args:
        file_path (str): File path.
        first_pointer (str): Current variable holding first pointer to avoid setting if already set.
        debug (bool): Prints debug statements.

    Returns:
        str: First pointer in F3DEX2 file (in hexadecimal).
    """
    if file_path != "":
        if not os.path.exists(file_path):
            error_message(f"Main file not found {file_path}.")
            exit(1)
        # Setting first main pointer
        if first_pointer == -1 or first_pointer == "-1":
            if debug:
                print(f"First pointer in {os.path.basename(file_path)} set to {first_pointer}")
            return find_first_pointer_original_character(file_path)
    return -1

# Updating pointer data
def update_pointer_data(file_path,destination_path,current_location,hex_location_section,offset_to_add,num_bytes=4,pointers_overwritten=0,force_offset=0,hex_location_range_section=65535,internal_file_resource=False):
    """
    Updates pointers in a file for ROM usage based on offset and amount given. (Finds pointers based on previous pointer location) 

    Args:
        file_path (str): Source file.
        destination_path (str): Output that the changes go to.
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
    hex_content = read_hex_from_offset(file_path, current_location, num_bytes)

    # Loop with internal file resource
    if not internal_file_resource:
        update_pointer_data(file_path,destination_path,args.internal_file_resource_offset,hex_location_section,offset_to_add,num_bytes,pointers_overwritten,0,hex_location_range_section,True)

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

    # Loopping through file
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

