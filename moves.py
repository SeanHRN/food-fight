import json
import csv
import os.path
import abilities
import random
import json
import sys
import itertools
import math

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

major_status_set = {"burn", "sleep", "paralyze", "poison", "freeze"}
minor_status_set = {"confuse", "infatuate"}

moves_dict = {}

if os.path.isfile("moves.json"):
    with open("moves.json", "r", encoding="UTF-8") as moves_file:
        move_data = json.load(moves_file)
        for move in move_data["moves"]:
            move_temp = {}
            for mkey, mvalue in move.items():
                move_temp[mkey] = mvalue
            moves_dict[move_temp["name"]] = move_temp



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


def check_can_be_poisoned(user, target):
    # Returns int:  Reason
    #               0: Can be poisoned
    #               1: Can't be poisoned due to type / no corrosion
    #               2: Can't be poisoned because the target already has a non-poison status
    #               3: Can't be poisoned because the target is already poisoned.
    #               4: Can't be poisoned because the target is substituted.
    if "poison" in target["types"] or "steel" in target["types"] and user["ability"] != "corrosion":
        return 1
    if target["substituted"] is True:
        return 4
    match target["status"]:
        case "poison":
            return 3
        case "none":
            return 0
        case _:
            return 2

def check_can_be_burned(user, target):
    if "fire" in target["types"]\
        or target["ability"] == "water veil" \
            or target["substituted"] is True \
                or target["status"] != "none":
        return False
    return True

def check_can_be_frozen(user, target):
    #if battle.curr_weather == "harsh sunlight":
    #    return False
    if target["ability"] in ["magma armor", "comatose", "purifying salt"]\
        or target["substituted"] is True:
        return False
    if target["status"] == "none" and "ice" not in target["types"]:
        return True
    else:
        return False

def check_accuracy(move_accuracy):
    if random.random() < move_accuracy / 100:
        return True
    print("It missed!")
    return False

def print_stat_level_change(target, stats, differences):
    for s, d in zip(stats, differences):
        if d > 0:
            print(target["name"] + "'s " + s + " increased by " + str(d) + " stage(s)!")
        elif d < 0:
            print(target["name"] + "'s " + s + " decreased by " + str(d) + " stage(s)!")

def change_stats(target, stats, levels):
    '''
    Use this to validate the math for a stat change.
    '''
    capped_levels = []
    differences = []
    for s, l in zip(stats, levels):
        current_stage = target["curr_stage_" + s]
        proposed_change = current_stage + l
        final_change = proposed_change
        difference = final_change - current_stage
        if proposed_change <= -6:
            final_change = -6
        elif proposed_change >= 6:
            final_change = 6
        capped_levels.append(final_change)
        differences.append(difference)

    #print_stat_level_change(target, stats, capped_levels)
    print_stat_level_change(target, stats, differences)

def self_thaw(user):
    if user["status"] == "freeze":
        user["status"] = "none"
        print(user + " thawed out!")

def print_status_effect(target, status, already):
    if not already:
        if status != "freeze":
            print(target["name"] + " is " + status + "ed!")
        else:
            print(target["name"] + " is frozen solid!")
    else:
        print(target["name"] + " is already " + status + "ed!")

def print_ability_protect(user, target):
    print(user["name"] + " is protected by " + user["ability"].title() + "!")

def change_volatile_status_effect(target, status):
    if target["status"] == "none":
        target["status"] = status
        print_status_effect(target, status, False)

def do_status_move(user, move, target):
    #print(moves_dict[move]["effect_function"])
    #try:
    move_function = moves_dict[move]["effect_function"]
    if move_function != "none":
        move_function = globals()[move_function]
        #move_function = getattr(specific_moves, move_function)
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
    if moves_dict[move]["category"] == "physical":
        return phy_a, phy_d
    else:
        return spec_a, spec_d



### Attack/Contact Moves ###

def move_acid_spray(user, target):
    if check_accuracy(moves_dict["acid spray"]["accuracy"]):
        if target["ability"] == "bulletproof":
            print_ability_protect(user, target)
            return [3,0,0]
        change_stats(target, ["spec_def"], [-2])
        return [2,0,0]
    return [1,0,0]

def move_analyzed_impale(user, target):
    if check_accuracy(moves_dict["analyzed_impale()"]["accuracy"]):
        user["curr_hp"] -= int(user["hp"] / 16)
        user["curr_hp"] = max(0, user["curr_hp"])
        if user["curr_hp"] == 0:
            user["sd_counter_win"] = True
        print(user["name"] + " was damaged throwing its body!")
        if target["status"] == "poisoned":
            print("analyzed_impale() is boosted with poison!")
            return [2,2,1]
        return [2,1,1]
    return [1,0,0]

def move_baton_pass(user, target):
    return [4,0,0]

def move_chilling_water(user, target):
    if check_accuracy(moves_dict["chilling water"]["accuracy"]):
        change_stats(target, ["phy_att"], [-1])
        return [2,0,0]
    return [1,0,0]

def move_crunch(user, target):
    if check_accuracy(moves_dict["crunch"]["accuracy"]):
        if random.random() < 0.2:
            change_stats(target, ["phy_def"], [-1])
        return [2,0,0]
    return [1,0,0]

def move_drum_solo(user, target):
    '''
    TODO: The fighter switch system will need to be able to refresh this.
    '''
    if check_accuracy(moves_dict["drum solo"]["accuracy"]):
        if "used_drum_solo" in user and user["used_drum_solo"] is True:
                return [0,0,0]
        user["used_drum_solo"] = True
        return [2,0,0]
    return [1,0,0]

def move_heat_crash(user, target):
    # Python match-case doesn't have fall-through,
    # so there are no explicit breaks.
    if check_accuracy(moves_dict["heat crash"]["accuracy"]):
        percentage = target["weight"] / user["weight"]
        match percentage:
            case _ if percentage > 0.5:
                return [2,40,0]
            case _ if percentage >= .3335:
                return [2,60,0]
            case _ if percentage >= 25.01:
                return [2,80,0]
            case _ if percentage >= 20.01:
                return [2,100,0]
            case _:  #percentage <= 20.0
                return [2,120,0]
    return [1,0,0]

def move_hex(user, target):
    if check_accuracy(moves_dict["hex"]["accuracy"]):
        if target["status"] in major_status_set:
            return [2, 2, 1]
        return [2,0,0]
    return [1,0,0]

def move_ice_punch(user, target):
    if check_accuracy(moves_dict["ice punch"]["accuracy"]):
        if random.random() < 0.1:
            change_volatile_status_effect(target, "freeze")
        return [2,0,0]
    return [1,0,0]

def move_lunge(user, target):
    if check_accuracy(moves_dict["lunge"]["accuracy"]):
        change_stats(target, ["phy_att"], [-1])
        return [2,0,0]
    return [1,0,0]

def move_facade(user, target):
    if check_accuracy(moves_dict["facade"]["accuracy"]):
        if user["status"] in ["poison", "burn", "paralyze"]:
            print("Facade damage doubled!")
            return [2,2,1]
        return [2,0,0]
    return [1,0,0]

def move_scald(user, target):
    self_thaw(user)
    if check_accuracy(moves_dict["scald"]["accuracy"]):
        if random.random() < 0.3:
            target["status"] = "burn"
            print(target["name"] + " is burned!")
        return [2,0,0]
    return [1,0,0]

def move_sludge_bomb(user, target):
    if check_accuracy(moves_dict["sludge bomb"]["accuracy"]):
        if random.random() < 0.3:
            if check_can_be_poisoned(user, target) == 0:
                change_volatile_status_effect(target, "poison")
        return [2,0,0]
    return [1,0,0]

def move_shadow_ball(user, target):
    if check_accuracy(moves_dict["shadow ball"]["accuracy"]):
        if random.random() < 0.2:
            change_stats(target, ["spec_def"], [-1])
        return [2,0,0]
    return [1,0,0]

def move_scrape(user, target):
    if check_accuracy(moves_dict["scrape()"]["accuracy"]):
        poison_reason = check_can_be_poisoned(user, target)
        if poison_reason == 0:
            change_volatile_status_effect(target, "poison")
        elif poison_reason == 3:
            print_status_effect(target,"poison", True)
        if poison_reason in [0,3]:
            change_stats(user, ["spec_att","phy_def","spec_def"], [2,-1,-1])
        elif poison_reason in [1,2]:
            return[0,0,0]
        return[3,0,0]
    return [1,0,0]

def move_stiletto_sting(user, target):
    if check_accuracy(moves_dict["stiletto sting"]["accuracy"]):
        if check_can_be_poisoned(user, target) == 0:
            target["status"] = "poison"
            target["badly_poison_level"] = 1
            print_status_effect(target, "badly poison", False)
        return[2,0,0]
    return [1,0,0]

def move_substitute(user, target):
    sub_hp = math.floor(user["hp"] * .25)
    if user["curr_hp"] <= sub_hp:
        print("Substitute failed! Not enough HP!")
    else:
        if user["substituted"] is False:
            user["substituted"] = True
            user["substitute_hp"] = sub_hp


def move_sucker_punch(user, target):
    if check_accuracy(moves_dict["sucker punch"]["accuracy"]):
        try:
            if moves_dict[target["queued_move"]]["category"] != "status":
                return [2,0,0]
            return [0,0,0]
        except KeyError: # In case the opponent recalls.
            return [0, 0, 0]

def move_toxic(user, target):
    '''
    Toxic specifically sets the badly poison level to 1.
    '''
    if check_accuracy(moves_dict["toxic"]["accuracy"]):
        if check_can_be_poisoned(user, target) != 0:
            print("It had no effect!")
        else:
            target["status"] = "poison"
            target["badly_poison_level"] = 1
            print_status_effect(target, "badly poison", False)
        return [3,0,0]
    return [1,0,0]

def move_u_turn(user, target):
    '''
    Properly fill this in when the team system is working.
    '''
    if check_accuracy(moves_dict["u-turn"]["accuracy"]):
        return [4,0,0]
    return [1,0,0]




# Status Moves

def move_autotomize(user, target):
    change_stats(user, ["speed"], [2])
    user["weight"] -= 100.0
    if user["weight"] < 0.1:
        user["weight"] = 0.1

def move_belly_drum(user, target):
    #print_stat_level_change(user, ["phy_att"], [6])
    print(user["name"] + "'s HP went down!")
    user["curr_hp"] *= 0.5
    user["curr_hp"] = int(user["curr_hp"])
    user["curr_stage_phy_att"] = 6
    print(user["name"] + "'s Physical Attack maxed out!")

def move_dragon_dance(user, target):
    change_stats(user, ["phy_att", "speed"], [1, 1])

def move_protect(user, target):
    '''
    The count is refreshed during the battle loop as needed.
    '''
    allow_protect = False
    user["count_protect"] += 1

    if user["count_protect"] == 1:
        allow_protect = True
    else:
        chance = 1/(3**user["count_protect"])
        #print("chance: " + str(chance))
        if random.random() < chance:
            allow_protect = True
        else:
            print("Protect failed!")
            allow_protect = False
    if allow_protect:
        user["state_protect"] = True
    else:
        user["state_protect"] = False


def move_will_o_wisp(user, target):
    if check_accuracy(moves_dict["will-o-wisp"]["accuracy"]) and check_can_be_burned(user, target):
        target["status"] = "burn"


def heal_move_bitter_black(user, target):
    if check_accuracy(moves_dict["bitter black"]["accuracy"]):
        damage = calculate_interaction("bitter black damage only", user, target, True)
        heal_amount = int(damage * 0.5)
        if damage == 1:
            heal_amount = 1
        try:
            if user["held_item"] == "big root":
                heal_amount = int(heal_amount * 1.3)
        except KeyError:
            pass

        if user["curr_hp"] != user["hp"]:
            if target["ability"] != "liquid ooze":
                user["curr_hp"] = min(user["curr_hp"]+heal_amount, user["hp"])
                print(user["name"] + "'s HP is now: " + str(user["curr_hp"]))
                print("Healed by " + str(heal_amount) + " points.")
            else:
                user["curr_hp"] = max(user["curr_hp"]-heal_amount, 0)
                print(target["name"] + "'s Liquid Ooze made " + user["name"] + " lose " + str(heal_amount) + " points!")
        return [2,0,0]
    return [1,0,0]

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
    '''
    type_to_use = moves_dict[move]["type"]
    damage = 0
    move_power = moves_dict[move]["power"]
    # Irregular Effect
    try:
        move_function = moves_dict[move]["effect_function"]
    except KeyError:
        move_function = "none"

    if move_function != "none":
        #curr_irregular_move_function = getattr(moves, move_function)
        curr_irregular_move_function = globals()[move_function]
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

    if moves_dict[move]["category"] == "physical":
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
    if user["status"] == "burn" and moves_dict[move]["category"] == "physical":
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
            heal_function = moves_dict[move]["heal_effect_function"]
            #heal_function = getattr(specific_moves, heal_function)
            heal_function = globals()[move_function]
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
    if (moves_dict[user["queued_move"]]["attr_bypass_protect"] is True) or \
        (user["queued_move"] == "curse" and "ghost" in user["types"]):
        print("Protect bypassed!")
        return False
    if target["state_protect"] is True:
        print(target["name"] + " protected itself!")
        return True
    return False


