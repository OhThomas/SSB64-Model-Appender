# Functions for ssb_binary_model files.

# Copyright (C) 2026 Thomas Rader

import os
import binascii
import datetime
import shutil
import re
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

def error_message(e,cf=currentframe()):
    print(f'File "{os.path.basename(getframeinfo(cf).filename)}", line {cf.f_lineno}, An error occurred: \n{e}\n')
    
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
    return -1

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
        if first_pointer == -1:
            if debug:
                print(f"First pointer in {os.path.basename(file_path)} set to {first_pointer}")
            return find_first_pointer_original_character(file_path)
    return -1

# Updating pointer data
def update_pointer_data(file_path,destination_path,current_location,hex_location_section,offset_to_add,num_bytes=4,pointers_overwritten=0,force_offset=0,hex_location_range_section=65535):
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
        hex_location_range_section (int): if a pointer is less than this then we update it.

    Returns:
        None
    """
    # Setting variables
    hex_content = read_hex_from_offset(file_path, current_location, num_bytes)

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

