# This file (menu_setup.py) is deprecated and has been replaced by menu_group.py and menu_item.py.
# Its content has been removed to prevent accidental usage of an outdated module.
# All functionality has been migrated to the new, more robust F&B master modules.
# If you need to access menu setup, please use the new Menu Group Master and Menu Item Master.
#
# This file will be removed in future versions.


def show(parent, current_user, get_conn):
    """main.py navigate karta hai yahan."""
    for w in parent.winfo_children():
        w.destroy()
    MenuSetupFrame(parent, current_user, get_conn)