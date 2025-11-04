# models/data_store.py
from typing import Union, List

class DataStore:
    def __init__(self):
        self.user_names: List[Union[str, None]] = ["Operator A", "Operator B", "Opetator C"]
        self.operator_noregs: List[str] = []
        self.target_output: int = 100
        self.pin_admin: str = "55555"
        self.registered_line: str = "Pilih Line"

_data_store_instance = DataStore()

user_names = _data_store_instance.user_names
operator_noregs = _data_store_instance.operator_noregs  
target_output = _data_store_instance.target_output
pin_admin = _data_store_instance.pin_admin
registered_line = _data_store_instance.registered_line

def set_user_names(names_list: List[Union[str, None]]):
    global user_names
    user_names = names_list
    _data_store_instance.user_names = names_list 

def set_operator_noregs(noregs_list: List[str]):
    global operator_noregs
    operator_noregs = noregs_list
    _data_store_instance.operator_noregs = noregs_list 
def set_target_output(target: int):
    global target_output
    target_output = target
    _data_store_instance.target_output = target 

def set_pin_admin(pin: str):
    global pin_admin
    pin_admin = pin
    _data_store_instance.pin_admin = pin 
def set_registered_line(line: str):
    global registered_line
    registered_line = line
    _data_store_instance.registered_line = line  