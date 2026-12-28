import json
import csv
import os.path
import specific_moves
import abilities
import random

stage_multiplier_main_stats_dict = {
    -6: 2/8,
    -5: 2/7,
    -4: 2/6,
    -3: 2/5,
    -2: 1/2,
    -1: 2/3,
     0: 1,
     1: 3/2,
     2: 2,
     3: 5/2,
     4: 3,
     5: 7/2,
     6: 4
}


dinu_moves_set = {"scrape()", "analyzed_impale()"}

u_turn_set = {"u-turn", "later gator", "volt switch", "flip turn", "baton pass"}

healing_attack_set = {"drain punch"}

single_use_move_bool_set = {"used_drum_solo"}

damage_multiplier_poison = 1/8
damage_multiplier_badly_poison = 1/16
damage_multiplier_burn = 1/16

types_dict = {}

if os.path.isfile("type_chart.csv"):
    with open("type_chart.csv", newline='', encoding="UTF-8") as type_file:
        reader_obj_types = csv.reader(type_file)
        for row in reader_obj_types:
            type_temp = {
                "normal"   : row[1],
                "fire"     : row[2],
                "water"    : row[3],
                "electric" : row[4],
                "grass"    : row[5],
                "ice"      : row[6],
                "fighting" : row[7],
                "poison"   : row[8],
                "ground"   : row[9],
                "flying"   : row[10],
                "psychic"  : row[11],
                "bug"      : row[12],
                "rock"     : row[13],
                "ghost"    : row[14],
                "dragon"   : row[15],
                "dark"     : row[16],
                "steel"    : row[17],
                "fairy"    : row[18],
            }
            types_dict[row[0]] = type_temp

natures_dict = {}
if os.path.isfile("natures.json"):
    with open("natures.json", "r", encoding="UTF-8") as nature_file:
        nature_data = json.load(nature_file)
        nature_temp = {}
        for nature in nature_data["natures"]:
            for nkey, nvalue in nature.items():
                nature_temp[nkey] = nvalue
            natures_dict[nature_temp["name"]] = nature

def recall(ft, cancel_allowed):
    '''
    ft: Fighter
    cancel_allowed: Whether the user can cancel out of the recall.
    For regular swap: Yes.
    For U-turn and its variants: No.
    This only validates the teammate selection. It does not make the actual change.
    '''
    selected_teammate = -1
    print("Recalling " + ft["name"])
    usable_range = list(range(len(ft["team"])))
    if not cancel_allowed:
        usable_range.remove(ft["team_slot"])
    for teammate in ft["team"]:
        if teammate["koed"]:
            usable_range.remove(teammate["team_slot"])
    if not usable_range:
        print("No swappable teammates!")
        return -1
    while selected_teammate not in usable_range:
        for ic in usable_range:
            print(str(ic) + ": " + ft["team"][ic]["name"])
        while True:
            try:
                selected_teammate = int(input("Which character?\n"))
                break
            except ValueError:
                print("Selection must be a fighter number.")
    return selected_teammate

def do_u_turn_effect(user):
    return recall(user, False)

def protect_check(user, move, target):
    '''
    Situations where the move breaks the protect, or if the protect variant has
    additional effects, are handled in the individual move functions.
    '''
    if (specific_moves.moves_dict[user["queued_move"]]["attr_bypass_protect"] is True) or \
        (user["queued_move"] == "curse" and "ghost" in user["types"]):
        print("Protect bypassed!")
        return False
    if target["state_protect"] is True:
        print(target["name"] + " protected itself!")
        return True
    return False


def do_status_move(user, move, target):
    #print(specific_moves.moves_dict[move]["effect_function"])
    #try:
    move_function = specific_moves.moves_dict[move]["effect_function"]
    if move_function != "none":
        move_function = getattr(specific_moves, move_function)
        move_function(user, target)
        #return
    #except KeyError:
    #    print("Move Function for " + move + " not found!")
    return

def ability_check_category_1(user, move):
    '''
    For abilities that boost the move's power based on the move itself.
    '''
    try:
        ability_function = abilities.abilities_dict[user["ability"]]["effect_function"]
        if user["ability"] in abilities.ability_category_set[1]:
            curr_ability_function = getattr(abilities, ability_function)
            return curr_ability_function(user, move)
        return 1
    except KeyError:
        return 1

def ability_check_category_2(user, move):
    '''
    For abilities that boost STAB or are similar to STAB, such as Rocky Payload
    Return Values: First:  Addition to the STAB multiplier
                   Second: Move type change, as applicable
    '''
    try:
        ability_function = abilities.abilities_dict[user["ability"]]["effect_function"]
        if user["ability"] in abilities.ability_category_set[2]:
            curr_ability_function = getattr(abilities, ability_function)
            return curr_ability_function(user, move)
        return 0, "none"
    except KeyError:
        return 0, "none"

def ability_check_category_3(user, move, target, damage):
    '''
    For abilities that reduce the power of the move the target receives.
    It checks the alt effect function first, because I'm making abilities that
    affect both offense and defense use the alt effect function for defense.
    Just for consistency with the other functions, 'user' refers to the attacker,
    as opposed to the target, who is the user of this ability.
    The ability functions may use the term "attacker" instead of user.
    The return value is damage instead of a multiplier, because
    Sturdy would guarantee 1 HP.
    '''
    try:
        ability_function = abilities.abilities_dict[target["ability"]]["alt_effect_function"]
    except KeyError: # No alt function, so use the regular one, which should be category 3.
        ability_function = abilities.abilities_dict[target["ability"]]["effect_function"]
    if target["ability"] in abilities.ability_category_set[3]:
        curr_ability_function = getattr(abilities, ability_function)
        return curr_ability_function(user, move, target, damage)
    return damage

def ability_check_category_5(user, move, target):
    '''
    For abilities that activate when an opponent is knocked out.
    '''
    if user["ability"] in abilities.ability_category_set[5]:
        print(user["name"] + "'s " + user["ability"].title() + "!")
        ability_function = abilities.abilities_dict[user["ability"]]["effect_function"]
        curr_ability_function = getattr(abilities, ability_function)
        curr_ability_function(user, move, target)

def ability_check_category_6(user, target):
    '''
    For abilities that activate when the user enters the battle.
    '''
    if user["ability"] in abilities.ability_category_set[6] and user["used_entry_ability"] is False:
        ability_function = abilities.abilities_dict[user["ability"]]["effect_function"]
        curr_ability_function = getattr(abilities, ability_function)
        curr_ability_function(user, target)
        user["used_entry_ability"] = True

def ability_check_category_7(user, move, target, damage):
    '''
    For counter abilities.
    It used to be part of category 3 (defense), but it had to be split for sequencing
    purposes. For example, if Drain Punch hits Soup Dumpling to <=50% HP, the Drain Punch
    heal should happen before Soup Burst.
    '''
    try:
        ability_function = abilities.abilities_dict[target["ability"]]["alt_effect_function"]
    except KeyError: # No alt function, so use the regular one, which should be category 7.
        ability_function = abilities.abilities_dict[target["ability"]]["effect_function"]
    if target["ability"] in abilities.ability_category_set[7]:
        curr_ability_function = getattr(abilities, ability_function)
        curr_ability_function(user, move, target, damage)


def unusual_damage_stat_to_use_check(user, move, phy_a, spec_a, phy_d, spec_d):
    '''
    For unusual moves that break the usual physical/special stat interations.
    Return the [attack, defense] to use.

    Shell Side Arm: The only modifiers used are stat stages.
                    In a tie, it's a random pick.
    '''
    if move.lower() in ["psyshock", "psystrike", "secret sword"]:
        return spec_a, phy_d
    if move.lower() == "shell side arm":
        forecast_phy_att = stage_multiplier_main_stats_dict[user["curr_stage_phy_att"]] * user["phy_att"]
        forecast_spec_att = stage_multiplier_main_stats_dict[user["curr_stage_spec_att"]] * user["spec_att"]

        if (forecast_phy_att/phy_d) > (forecast_spec_att/spec_d):
            return phy_a, phy_d
        elif (forecast_phy_att/phy_d) < (forecast_spec_att/spec_d):
            return spec_a, spec_d
        if random.random() < 0.5:
            return phy_a, phy_d
        return spec_a, spec_d
    # Default
    if specific_moves.moves_dict[move]["category"] == "physical":
        return phy_a, phy_d
    else:
        return spec_a, spec_d

def calculate_interaction(move, user, target, for_move):
    '''
    Inputs:
        move
        user
        target
        for_move (whether this specific call is for something a specific move does)

    Return Values:
        [0-5] : The user U-turned, and the number is the replacement picked.
        10    : Normal output; no special instruction.
        Other : Just the damage, when damage_only is True.
        (I've made a copy of this function for specific_moves.py, and I'm just
        keeping the two the same for now.)
    '''
    type_to_use = specific_moves.moves_dict[move]["type"]
    damage = 0
    move_power = specific_moves.moves_dict[move]["power"]
    # Irregular Effect
    try:
        move_function = specific_moves.moves_dict[move]["effect_function"]
    except KeyError:
        move_function = "none"

    if move_function != "none":
        curr_irregular_move_function = getattr(specific_moves, move_function)
        result = curr_irregular_move_function(user, target)
        # Tuple Code System
        # [0]: 0: Failure, 1: Missed, 2: Success (Regular Interaction)
        #      3: Success OR Failed via Ability Resolve (Halt calculate_interaction() Immediately)
        #      4: U-Turn
        # [1]: Irregular damage to apply
        # [2]: 0: The return value is a damage addition. 1: The return value is a damage multiplier.
        if result[0] == 0:
            print("It failed!")
            return 10
        if result[0] == 1:
            return 10
        if result[0] == 2:
            if result[2] == 0:
                move_power += result[1]
            elif result[2] == 1:
                move_power *= result[1]
        if result[0] == 3:
            return 10
        #else: # result[0] == 4:

    # Ability Check Category 1: Offense abilities that start with the calculated move_power, such as Technician
    move_power *= ability_check_category_1(user, move)

    # Offense and Defense Stats
    phy_attack_stat = user["phy_att"] * stage_multiplier_main_stats_dict[float(user["curr_stage_phy_att"])]
    phy_def_stat = target["phy_def"] * stage_multiplier_main_stats_dict[float(target["curr_stage_phy_def"])]
    spec_attack_stat = user["spec_att"] * stage_multiplier_main_stats_dict[float(user["curr_stage_spec_att"])]
    spec_def_stat = target["spec_def"] * stage_multiplier_main_stats_dict[float(target["curr_stage_spec_def"])]

    if specific_moves.moves_dict[move]["category"] == "physical":
        attack_stat_to_use = phy_attack_stat
        def_stat_to_use = phy_def_stat
    else:
        attack_stat_to_use = spec_attack_stat
        def_stat_to_use = spec_def_stat

    attack_stat_to_use, def_stat_to_use = \
        unusual_damage_stat_to_use_check(user, move, phy_attack_stat, spec_attack_stat, phy_def_stat, spec_def_stat)

    damage = (((user["level"] * 2) / 5) + 2) * move_power

    damage *= (attack_stat_to_use/def_stat_to_use)
    damage /= 50

    # User Burned
    if user["status"] == "burn" and specific_moves.moves_dict[move]["category"] == "physical":
        damage *= 0.5
        print("Damage reduced because " + user["name"] + " is burned!")


    # Basic STAB, Ability STAB, and Ability STAB-like
    stab = 1.0
    stab_add, type_change = ability_check_category_2(user, move)
    stab += stab_add
    if type_change != "none":
        type_to_use = type_change
    if type_to_use in user["types"]:
        stab += 0.5
    damage *= stab
    #print("Total STAB multiplier: " + str(stab)) # Debugging

    # Type Effectiveness
    type_multiplier = 1.0
    for t in target["types"]:
        type_multiplier *= float(types_dict[type_to_use][t])
    damage *= type_multiplier
    damage = int(damage)

    # Ability Check Category 3: Defense abilities
    damage = ability_check_category_3(user, move, target, damage)

    if move in healing_attack_set:
        try:
            heal_function = specific_moves.moves_dict[move]["heal_effect_function"]
            heal_function = getattr(specific_moves, heal_function)
            heal_function(user, target, damage)
        except KeyError:
            print("Heal function not found for healing attack.")

    # Ability Check Category 7: Counter abilities
    ability_check_category_7(user, move, target, damage)

    # Damage Subtraction
    target["curr_hp"] -= int(damage)
    target["curr_hp"] = max(0, target["curr_hp"])


    # If this function call is being used for an effect of a move, return with the damage here.
    if for_move:
        return damage

    print("\n" + str(damage) + " damage to " + target["name"] + "!")

    # Thaw Check
    if type_to_use == "fire" and target["status"] == "freeze":
        target["status"] = "none"
        print(target["name"] + " thawed out!")

    match type_multiplier:
        case 4.0:
            print("It's extremely effective!\n")
        case 2.0:
            print("It's super effective!\n")
        case 0.5:
            print("It's not very effective...\n")
        case 0:
            print("It had no effect!\n")

    if move in u_turn_set:
        return do_u_turn_effect(user) # U-turn fighter selection as an int
    return 10