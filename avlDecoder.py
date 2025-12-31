import binascii
import datetime
import math

from IO_decoder import IODecoder

def crc16_ibm_from_hex(hex_string: str) -> int:
    """
    Calculate CRC-16/IBM over hex-encoded data.

    :param hex_string: Hex string (e.g. "01020304")
    :return: CRC value as integer
    """
    data = bytes.fromhex(hex_string)

    crc = 0x0000
    poly = 0xA001  # reflected 0x8005

    for byte in data:
        crc ^= byte
        for _ in range(8):
            if crc & 0x0001:
                crc = (crc >> 1) ^ poly
            else:
                crc >>= 1
            crc &= 0xFFFF

    return crc

io  = IODecoder()
class avlDecoder():
    def __init__(self):
        self.raw_data = ""
        self.initVars()

    def initVars(self):            # initilizing variables
        self.codecid        = 0
        self.no_records_i   = 0
        self.no_records_e   = 0
        self.crc_16         = 0
        self.avl_entries    = []
        self.avl_latest     = ""
        self.d_time_unix    = 0 
        self.d_time_local   = ""
        self.avl_io_raw     = ""
        self.priority       = 0
        self.lon            = 0
        self.lat            = 0
        self.alt            = 0
        self.angle          = 0
        self.satellites     = 0
        self.speed          = 0
        self.decoded_io     = {}

    def decodeAVL(self, data):
        self.raw_data      = data
        self.data_field_l  = int(data[8:16],16)*2                                # Data Field Length – size is calculated starting from Codec ID to Number of Data 2.
        self.total_io_size = self.data_field_l-4-2                               #-4=> subtract codecid and no of data, -2=> no of data at the end.
        self.io_end        = 20+self.total_io_size                               # 20=> start from timestamp
        self.codecid       = int(data[16:18], 16)                                # codecid
        self.no_record_i   = int(data[18:20], 16)                                # first no of total records
        self.no_record_e   = int(data[-10:-8], 16)                               # no of total records before crc-16 check
        self.crc_16        = int(data[-8:],16)                                   # crc-16 check
        self.first_io_start= 20                                                  # first io starting pos
        self.first_io_end  = math.ceil(self.total_io_size/ self.no_record_e)     # end pos for first io entry
        
        calc_crc = crc16_ibm_from_hex(data[16:-8])
        if self.crc_16 != calc_crc:
            raise ValueError(
                f"CRC mismatch:\n"
                f"  data       = {data}\n"
                f"  calculated = 0x{calc_crc:04X}\n"
                f"  expected   = 0x{self.crc_16:04X}\n"
                f"  trailer    = {data[-8:]}"
            )

        if(self.codecid == 8 and (self.no_record_i == self.no_record_e)):
            # record_entries     = data[20:-10]                                    # entry data
            record_entries = data[self.first_io_start: self.io_end ]               # entry data

            entries_size     = len(record_entries)                                 # total no of entries
            division_size    = int(len(record_entries)/ self.no_record_i)          # division size
            self.avl_entries = []

            print("old size:", entries_size, "division:", division_size)
            print("new size:", self.total_io_size, "division:", self.total_io_size/ self.no_record_e)

            for i in range(0, entries_size, division_size): 
                self.avl_entries.append(record_entries[i:i+division_size])         # splitting into chunks

            
            self.avl_latest   = record_entries[0:self.first_io_end]                # latest avl data packets
            
            self.avl_latest_1   = self.avl_entries[0]    

            print("________________________________________")
            print("old:", self.avl_entries[0])
            print("new:", self.avl_latest)
            print("‾‾‾‾‾‾‾‾‾‾‾‾‾‾‾‾‾‾‾‾‾‾‾‾‾‾‾‾‾‾‾‾‾‾‾‾‾‾‾‾")

            self.d_time_unix  = int(self.avl_latest[0:16],16)                      # device time unix
            self.d_time_local = self.unixtoLocal(self.d_time_unix)                 # device time local
            self.priority     = int(record_entries[16:18], 16)                     # device data priority
            self.lon          = int(record_entries[18:26], 16)                     # longitude
            self.lat          = int(record_entries[26:34], 16)                     # latitude
            self.alt          = int(record_entries[34:38], 16)                     # altitude
            self.angle        = int(record_entries[38:42], 16)                     # angle
            self.satellites   = int(record_entries[42:44], 16)                     # no of satellites
            self.speed        = int(record_entries[44:48], 16)                     # speed
        
            self.avl_io_raw   = self.avl_latest[48:]                               # avl io data raw
            print("raw io",self.avl_io_raw)                                       

            self.decoded_io   = io.dataDecoder(self.avl_io_raw)                    # decoded avl data
            return self.getAvlData()
        else:
            return -1
 
    def getDateTime(self):                                                         # system time
        return datetime.datetime.now().strftime("%d/%m/%Y %H:%M:%S")

    def unixtoLocal(self, unix_time):                                              # unix to local time
        time = datetime.datetime.fromtimestamp(unix_time/1000)
        return f"{time:%Y-%m-%d %H:%M:%S}"
        
    def getAvlData(self):
        data = {
            "sys_time"   : self.getDateTime(),
            "codecid"    : self.codecid,
            "no_record_i": self.no_record_i,
            "no_record_e": self.no_record_e,
            "crc-16"     : self.crc_16,
            # "avl_entries": self.avl_entries,
            # "avl_latest" : self.avl_latest,
            "d_time_unix" : self.d_time_unix,
            "d_time_local": self.d_time_local,
            "priority"    :self.priority,  
            "lon"         :self.lon,
            "lat"         :self.lat,
            "alt"         :self.alt,       
            "angle"       :self.angle,     
            "satellites"  :self.satellites,
            "speed"       :self.speed,
            "io_data"     :self.decoded_io    
        }
        return data

    def getRawData(self):
        return self.raw_data


if __name__ == "__main__":
    data = b'00000000000004d2081d00000176ccb789480000000000000000000000000000000000060301000200b40002422dea430f150148000000000000000176ccb69ee80000000000000000000000000000000000060301000200b40002422de8430f150148000000000000000176ccb5b4880000000000000000000000000000000000060301000200b40002422de6430f160148000000000000000176ccb4ca280000000000000000000000000000000000060301000200b40002422de6430f130148000000000000000176ccb3dfc80000000000000000000000000000000000060301000200b40002422de6430f160148000000000000000176ccb2f5680000000000000000000000000000000000060301000200b40002422de6430f110148000000000000000176ccb20b080000000000000000000000000000000000060301000200b40002422de4430f110148000000000000000176cc96f1880000000000000000000000000000000000040301000200b400000148000000000000000176cc9607280000000000000000000000000000000000040301000200b400000148000000000000000176cc951cc80000000000000000000000000000000000040301000200b400000148000000000000000176cc9432680000000000000000000000000000000000040301000200b400000148000000000000000176cc9348080000000000000000000000000000000000040301000200b400000148000000000000000176cc925da80000000000000000000000000000000000040301000200b400000148000000000000000176cc9173480000000000000000000000000000000000040301000200b400000148000000000000000176cc900be80000000000000000000000000000000000040301000200b400000148000000000000000176cc8f96b80000000000000000000000000000000000040301000200b400000148000000000000000176cc8eac580000000000000000000000000000000000040301000200b400000148000000000000000176cc8d4cc80200000000000000000000000000000002040301000200b400000148000000000000000176cc8d06780000000000000000000000000000000000040301000200b400000148000000000000000176cc8c1c180000000000000000000000000000000000040301000200b400000148000000000000000176cc8b31b80000000000000000000000000000000000040301000200b400000148000000000000000176cc8a47580000000000000000000000000000000000040301000200b400000148000000000000000176cc895cf80000000000000000000000000000000000040301000200b400000148000000000000000176cc8872980000000000000000000000000000000000040301000200b400000148000000000000000176cc8788380000000000000000000000000000000000040301000200b400000148000000000000000176cc869dd80000000000000000000000000000000000040301000200b400000148000000000000000176cc85b3780000000000000000000000000000000000040301000200b400000148000000000000000176cc84c9180000000000000000000000000000000000040301000200b400000148000000000000000176cc83deb80000000000000000000000000000000000040301000200b40000014800000000001d000027ca'
    # data = b'000000000000003608010000016B40D8EA30010000000000000000000000000000000105021503010101425E0F01F10000601A014E0000000000000000010000C7CF'
    # data = b'000000000000004308020000016B40D57B480100000000000000000000000000000001010101000000000000016B40D5C198010000000000000000000000000000000101010101000000020000252C'
    avl = avlDecoder()
    res = avl.decodeAVL(data)
    print(res)
    # avldata = avl.getAvlData()
    # print(avldata)


