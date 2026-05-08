from aiogram.fsm.state import State, StatesGroup


class DehqonReg(StatesGroup):
    full_name = State()
    phone = State()
    address = State()
    location = State()
    watermelon_variety = State()
    field_area = State()
    expected_harvest = State()
    ready_date = State()
    photos = State()


class SavdogorReg(StatesGroup):
    full_name = State()
    phone = State()
    region = State()
    capacity = State()
    truck_type = State()
    destination = State()


class SearchState(StatesGroup):
    variety = State()
    location_search = State()
