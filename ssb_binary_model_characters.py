# Character data like attribute and internal file resource offsets.

attribute_offsets = {
    "Mario": "0x428",                         # 0x00 MARIO
    "Fox": "0x46C",                           # 0x01 FOX
    "Donkey Kong": "0x4A4",                   # 0x02 DONKEY
    "Samus": "0x610",                         # 0x03 SAMUS
    "Luigi": "0x580",                         # 0x04 LUIGI
    "Link": "0x708",                          # 0x05 LINK
    "Yoshi": "0x47C",                         # 0x06 YOSHI
    "Captain Falcon": "0x488",                # 0x07 CAPTAIN
    "Kirby": "0x808",                         # 0x08 KIRBY
    "Pikachu": "0x41C",                       # 0x09 PIKACHU
    "Jigglypuff": "0x474",                    # 0x0A JIGGLYPUFF
    "Ness": "0x5BC",                          # 0x0B NESS
    "Master Hand": "0xE8",                    # 0x0C BOSS
    "Metal Mario": "0x2A8",                   # 0x0D METAL
    "Polygon Mario": "0x298",                 # 0x0E NMARIO
    "Polygon Fox": "0x2A4",                   # 0x0F NFOX
    "Polygon Donkey Kong": "0x298",           # 0x10 NDONKEY
    "Polygon Samus": "0x3BC",                 # 0x11 NSAMUS
    "Polygon Luigi": "0x298",                 # 0x12 NLUIGI
    "Polygon Link": "0x2D8",                  # 0x13 NLINK
    "Polygon Yoshi": "0x2B8",                 # 0x14 NYOSHI
    "Polygon Captain Falcon": "0x29C",        # 0x15 NCAPTAIN
    "Polygon Kirby": "0x2C0",                 # 0x16 NKIRBY
    "Polygon Pikachu": "0x2A8",               # 0x17 NPIKACHU
    "Polygon Jigglypuff": "0x2A0",            # 0x18 NJIGGLY
    "Polygon Ness": "0x2F0",                  # 0x19 NNESS
    "Giant Donkey Kong": "0x3C8",             # 0x1A GDONKEY
    "Falco": "0x474",                         # 0x1D FALCO
    "Ganondorf": "0x48C",                     # 0x1E GND
    "Young Link": "0x760",                    # 0x1F YLINK
    "Dr. Mario": "0x4A4",                     # 0x20 DRM
    "Wario": "0x51C",                         # 0x21 WARIO
    "Dark Samus": "0x6BC",                    # 0x22 DSAMUS
    "E Link": "0x708",                        # 0x23 ELINK
    "J Samus": "0x610",                       # 0x24 JSAMUS
    "J Ness": "0x5BC",                        # 0x25 JNESS
    "Lucas": "0x618",                         # 0x26 LUCAS
    "J Link": "0x708",                        # 0x27 JLINK
    "J Captain Falcon": "0x488",              # 0x28 JFALCON
    "J Fox": "0x46C",                         # 0x29 JFOX
    "J Mario": "0x428",                       # 0x2A JMARIO
    "J Luigi": "0x580",                       # 0x2B JLUIGI
    "J Donkey Kong": "0x4A4",                 # 0x2C JDK
    "E Pikachu": "0x41C",                     # 0x2D EPIKA
    "J Jigglypuff": "0x474",                  # 0x2E JPUFF
    "E Jigglypuff": "0x474",                  # 0x2F EPUFF
    "J Kirby": "0x808",                       # 0x30 JKIRBY
    "J Yoshi": "0x47C",                       # 0x31 JYOSHI
    "J Pikachu": "0x41C",                     # 0x32 JPIKA
    "E Samus": "0x610",                       # 0x33 ESAMUS
    "Bowser": "0x47C",                        # 0x34 BOWSER
    "Giga Bowser": "0x47C",                   # 0x35 GBOWSER
    "Mad Piano": "0x42C",                     # 0x36 PIANO
    "Wolf": "0x4C4",                          # 0x37 WOLF
    "Conker": "0x5DC",                        # 0x38 CONKER
    "Mewtwo": "0x548",                        # 0x39 MTWO
    "Marth": "0x524",                         # 0x3A MARTH
    "Sonic": "0x58C",                         # 0x3B SONIC
    "Sandbag": "0x488",                       # 0x3C SANDBAG
    "Super Sonic": "0x58C",                   # 0x3D SSONIC
    "Sheik": "0x4B0",                         # 0x3E SHEIK
    "Marina": "0x560",                        # 0x3F MARINA
    "King Dedede": "0x5A4",                   # 0x40 DEDEDE
    "Goemon": "0x91C",                        # 0x41 GOEMON
    "Peppy": "0x474",                         # 0x42 PEPPY
    "Slippy": "0x4AC",                        # 0x43 SLIPPY
    "Banjo & Kazooie": "0x898",               # 0x44 BANJO
    "Metal Luigi": "0x418",                   # 0x45 MLUIGI
    "Ebisumaru": "0x9C0",                     # 0x46 EBI
    "Dragon King": "0x5F4",                   # 0x47 DRAGONKING
    "Crash Bandicoot": "0x5CC",               # 0x48 CRASH
    "Peach": "0x59C",                         # 0x49 PEACH
    "Roy": "0x4D4",                           # 0x4A ROY
    "Dr. Luigi": "0x568",                     # 0x4B DRL
    "Lanky Kong": "0x580",                    # 0x4C LANKY
    "Polygon Wario": "0x2B0",                 # 0x4D NWARIO
    "Polygon Lucas": "0x308",                 # 0x4E NLUCAS
    "Polygon Bowser": "0x2D0",                # 0x4F NBOWSER
    "Polygon Wolf": "0x2BC",                  # 0x50 NWOLF
    "Polygon Dr. Mario": "0x2B0",             # 0x51 NDRM
    "Polygon Sonic": "0x30C",                 # 0x52 NSONIC
    "Polygon Sheik": "0x2B4",                 # 0x53 NSHEIK
    "Polygon Marina": "0x2B8",                # 0x54 NMARINA
    "Polygon Falco": "0x2BC",                 # 0x55 NFALCO
    "Polygon Ganondorf": "0x32C",             # 0x56 NGND
    "Polygon Dark Samus": "0x3D4",            # 0x57 NDSAMUS
    "Polygon Marth": "0x2CC",                 # 0x58 NMARTH
    "Polygon Mewtwo": "0x2D4",                # 0x59 NMTWO
    "Polygon King Dedede": "0x2B4",           # 0x5A NDEDEDE
    "Polygon Young Link": "0x2F0",            # 0x5B NYLINK
    "Polygon Goemon": "0x3F0",                # 0x5C NGOEMON
    "Polygon Conker": "0x3FC",                # 0x5D NCONKER
    "Polygon Banjo & Kazooie": "0x4A8",       # 0x5E NBANJO
    "Polygon Peach": "0x428",                 # 0x5F NPEACH
    "Polygon Crash Bandicoot": "0x2C0",       # 0x60 NCRASH
}

internal_file_resource_offset = {
    # Original SSB64 characters
    "Mario": "0x5724",                          # 0128
    "Metal Mario": "0x3FFFC",		            # 012C
    "Polygon Mario": "0x3FFFC",					# 012D
    "Fox": "0x6364",					        # 0139
    "Polygon Fox": "0x3FFFC",					# 012F
    "Donkey Kong": "0xB354",					# 013D
    "Polygon Donkey Kong": "0x3FFFC",			# 0134
    "Giant Donkey Kong": "0xB354",				# 013D
    "Samus": "0x3FFFC",					        # 0140
    "Polygon Samus": "0x3FFFC",					# 0135
    "Luigi": "0x5E94",					        # 0143
    "Polygon Luigi": "0x3FFFC",					# 012D
    "Link": "0xA4D4",					        # 0144
    "Polygon Link": "0x3FFFC",					# 0136
    "Kirby": "0x178C4",					        # 0148
    "Polygon Kirby": "0x3FFFC",					# 0131
    "Jigglypuff": "0x3FFFC",					# 014A
    "Polygon Jigglypuff": "0x3FFFC",		    # 0132
    "Captain Falcon": "0xA1A4",                 # 014C
    "Polygon Captain Falcon": "0x3FFFC",        # 0137
    "Ness": "0x9DF4",                           # 014F
    "Polygon Ness": "0x3FFFC",					# 0138
    "Pikachu": "0x6784",					    # 0155
    "Polygon Pikachu": "0x3FFFC",			    # 0133
    "Yoshi": "0x8344",					        # 0152
    "Polygon Yoshi": "0x3FFFC",					# 0130
    "Master Hand": "0x3FFFC",					# 0158
    # Smash Remix additions
    "Falco": "0x3FFFC",					        # 08AC
    "Ganondorf": "0x3FFFC",					    # 08B0
    "Young Link": "0x3FFFC",					# 08B3
    "Dr. Mario": "0x9334",					    # 08B5
    "Wario": "0x3FFFC",					        # 08F9
    "Dark Samus": "0x3FFFC",					# 08D4
    "Lucas": "0x10BB4",					        # 0918
    "Bowser": "0x3FFFC",					    # 09B7
    "Giga Bowser": "0x3FFFC",					# 0A81
    "Mad Piano": "0x3FFFC",					    # 0A99
    "Wolf": "0x3FFFC",                          # 0B59
    "Conker": "0x3FFFC",                        # 0C1F
    "Mewtwo": "0x3FFFC",                        # 0B7C
    "Marth": "0x3FFFC",                         # 0CCB
    "Sonic": "0x3FFFC",                         # 0DA9
    "Sandbag": "0x3FFFC",                       # 0DDE
    "Super Sonic": "0x3FFFC",                   # 0E33
    "Sheik": "0x3FFFC",					        # 0E6E
    "Marina": "0x3FFFC",					    # 0F2F
    "King Dedede": "0x3FFFC",					# 0FFE
    "Goemon": "0x3FFFC",					    # 10C2
    "Peppy": "0x3FFFC",					        # 1103
    "Slippy": "0x3FFFC",					    # 1106
    "Banjo-Kazooie": "0x3FFFC",					# 1190
    "Metal Luigi": "0x3FFFC",					# 1236
    "Ebisumaru": "0x3FFFC",					    # 1238
    "Dragon King": "0x4314",					# 1269
    "Crash": "0x3FFFC",					        # 12CD
    "Peach": "0x3FFFC",					        # 136F
    "Roy": "0x3FFFC",					        # 142B
    "Dr. Luigi": "0x3BEC",					    # 144C
    "Lanky Kong": "0x3FFFC",					# 1457
    # Smash Remix J (Japanese) and E (European) variants
    "E Link": "0xA4D4",					        # 0144
    "J Samus": "0x3FFFC",					    # 0140
    "J Ness": "0x9DF4",					        # 014F
    "J Link": "0xA4D4",					        # 096D
    "J Captain Falcon": "0xA1A4",				# 014C
    "J Fox": "0x6364",					        # 0139
    "J Mario": "0x5744",					    # 0974
    "J Luigi": "0x5E74",					    # 0976
    "J Donkey Kong": "0xB354",					# 013D
    "E Pikachu": "0x6784",					    # 0155
    "J Jigglypuff": "0x3FFFC",					# 014A
    "E Jigglypuff": "0x3FFFC",					# 014A
    "J Kirby": "0x178C4",					    # 0148
    "J Yoshi": "0x8344",					    # 0152
    "J Pikachu": "0x6784",					    # 0155
    "E Samus": "0x3FFFC",					    # 0140
    # Smash Remix polygons
    "Polygon Wario": "0x3FFFC",					# 0F29
    "Polygon Lucas": "0x41EC",					# 0F2B
    "Polygon Bowser": "0x3FFFC",				# 0FDD
    "Polygon Wolf": "0x3FFFC",					# 0FDF
    "Polygon Dr. Mario": "0x3FFFC",				# 133D
    "Polygon Sonic": "0x3FFFC",					# 0FEE
    "Polygon Sheik": "0x3FFFC",					# 0FF0
    "Polygon Marina": "0x3FFFC",				# 1044
    "Polygon Falco": "0x3FFFC",					# 10F1
    "Polygon Ganondorf": "0x3FFFC",				# 10F3
    "Polygon Dark Samus": "0x3FFFC",			# 0135
    "Polygon Marth": "0x3FFFC",					# 1257
    "Polygon Mewtwo": "0x3FFFC",				# 1259
    "Polygon King Dedede": "0x1DB4",			# 125B
    "Polygon Young Link": "0x3FFFC",			# 1265
    "Polygon Goemon": "0x3FFFC",				# 12BA
    "Polygon Conker": "0x3FFFC",				# 12BC
    "Polygon Banjo-Kazooie": "0x3FFFC",			# 12BE
    "Polygon Peach": "0x3FFFC",					# 1509
    "Polygon Crash": "0x3FFFC",					# 150F
    # Alternate model used by Sonic
    "Classic Sonic": "0x3FFFC",					# 0E39
}