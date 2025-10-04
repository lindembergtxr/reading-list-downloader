from modules.reader import extract_reading_list
from modules.ao3 import download_reading_list
from modules.utils import INPUT_DIR

def main():
    extract_reading_list(INPUT_DIR)

    download_reading_list()
    
if __name__ == "__main__":
    main()