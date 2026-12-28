import math
import itertools
import os.path
import random
import sys
import csv
import json
import moves
import specific_moves
import abilities
import re
import numbers

sys.path.append(os.getcwd())


def case_change(move):
    if move in moves.dinu_moves_set:
        return move
    else:
        return move.title()

def test_character(f):
    print(f["curr_hp"])

def check_multi_hit_variable_type_1(user):
    if user["ability"] == "skill link":
        print(user["name"] + "'s attack is boosted by Skill Link!")
        return 5
    random_number = random.random()
    if random_number < .125:
        return 5
    if random_number < .25:
        return 4
    if random_number < .375:
        return 3
    return 2

def do_turn(user, move, target):
    # By using check_round_middle,
    # returns False: Target is not out of HP
    # returns True:  Target is out of HP. The fight is over.
    # Second return value:  10: Nothing
    #                      0-5: User used U-turn, and this is the move selection.
    # Third return value: 
    # TODO: Check when U-Turn defeats an opponent.
    print("\n--------------")
    # Experimental: Freeze/Paralysis Status
    if user["status"] == "freeze":
        freeze_number = random.random()
        if freeze_number <= .2:
            user["status"] = "none"
            print(user["name"] + " thawed out!")
        else:
            print(user["name"] + " is frozen solid!")
            return False, 10
    print(user["name"] + " used " + case_change(move) + "!\n")

    if not move in specific_moves.moves_dict:
        print("\"" + move + "\"" + " was not found!")
        return False

    if specific_moves.moves_dict[move]["category"] == "status":
        moves.do_status_move(user, move, target)

    # Uses a loop so that multi-hit moves can work.
    elif specific_moves.moves_dict[move]["category"] != "status":
        if moves.protect_check(user, move, target) is False:
            try:
                curr_instances = specific_moves.moves_dict[move]["instances"]
                if not isinstance(curr_instances, numbers.Number):
                    if curr_instances == "variable_type_1":
                        curr_instances = check_multi_hit_variable_type_1(user)
            except KeyError:
                curr_instances = 1

            for _ in itertools.repeat(None, curr_instances):
                move_output = moves.calculate_interaction(move, user, target, False)
                if move in moves.u_turn_set and move_output in range(len(user["team"])):
                    return False, move_output
                if check_round_middle(user, target):    # If someone is out of HP, return true. If not, keep going.
                    return True, move_output
    return False, 10

def check_print_hp(fighter_a, fighter_b):
    l = [fighter_a, fighter_b]
    longest_name_hp = max([fighter_a["name"], fighter_b["name"]], key=len)
    for f in l:
        padding = " " * (len(longest_name_hp) - len(f["name"]))
        print("   " + f["name"] + padding + "   HP: " + str(f["curr_hp"]))
    print("\n")

def check_print_status(fighter_a, fighter_b):
    l = [fighter_a, fighter_b]
    for f in l:
        if f["status"]:
            print("Status effect(s) on " + f["name"] + ": ", end="")
            for s in f["status"]:
                print(s)

def check_round_start(fighter_a, fighter_b):
    l = [fighter_a, fighter_b]
    for f in l:
        f["state_protect"] = False

def check_round_middle(fighter_a, fighter_b):
    check_print_hp(fighter_a, fighter_b)
    for f in [fighter_a, fighter_b]:
        if f["curr_hp"] <= 0:
            print("\n" + f["name"] + " fainted!")
    return fighter_a["curr_hp"] <= 0 or fighter_b["curr_hp"] <= 0

def check_round_end(fighter_a, fighter_b):
    l = [fighter_a, fighter_b]
    for fi in l:
        if fi["status"] == "poison":
            if fi["badly_poisoned"]:
                fi["curr_hp"] -= int(fi["hp"] * \
                    float(fi["badly_poisoned_level"]) * moves.damage_multiplier_badly_poison)
                fi["badly_poisoned_level"] += moves.damage_multiplier_badly_poison
            else:
                fi["curr_hp"] -= int(fi["hp"] * moves.damage_multiplier_poison)
            fi["curr_hp"] = max(0, fi["curr_hp"])
            print(fi["name"] + " is hurt by poison!")
        elif fi["status"] == "burn":
            fi["curr_hp"] -= int(fi["hp"] * moves.damage_multiplier_burn)
            print(fi["name"] + " is hurt by burn!")
        fi["curr_hp"] = max(0, fi["curr_hp"])
        print("HP is now: " + str(fi["curr_hp"]))
        if fi["curr_hp"] == 0:
            fi["koed"] = True

def do_battle(fighter_a, fighter_b, suspend_code, swap_list):
    #print("suspend code: " + str(suspend_code))
    #print("do_battle started with: " + str(suspend_code) + " and " + str(swap_list))
    #
    # Per round:
    #     1. Check starting conditions.
    #     2. Get move inputs. The user may use numbers 0-3 or the full name of the move.
    #     3. Check who goes first based on priority and speed.
    #     4. Do the first move.
    #     5. Check the result.
    #     6. Do the second move.
    #     7. Check the result.
    #
    # Suspend/Battle Code: 0: The battle is normal.
    #                      1: Fighter A did a recall.
    #                      2: Fighter B did a recall.
    #
    # Return Values: [0: Exit code string
    #                 1: Team that will swap
    #                 2: Index of the swap-in fighter
    #                 3: If the user does a U-Turn: True   - End of the round.
    #                                               False: - Suspend, so keep the round going.]
    #
    # Check the conditions of the completion of the battle to break ties.

    # EXPERIMENTAL: Abilities on summon
    #print("a entry ability: " + str(fighter_a["used_entry_ability"]))
    #print("b entry ability: " + str(fighter_b["used_entry_ability"]))
    #print("start of do_battle")
    #print("suspend_code: " + str(suspend_code))
    #print("/1/1/1")
    moves.ability_check_category_6(fighter_a, fighter_b)
    moves.ability_check_category_6(fighter_b, fighter_a)
    recall_next_f = [-1, -1]
    while (fighter_a["curr_hp"] > 0 and fighter_b["curr_hp"] > 0):

        print()
        check_round_start(fighter_a, fighter_b)

        turn_priority = {"a" : 0, "b" : 0}
        if suspend_code == 0:
            for index_f, fi in enumerate([fighter_a, fighter_b]):
                selected_move = ""
                sufficient_pp = False
                while (selected_move not in fi["moves"] and sufficient_pp is False):
                    # Print the moves.
                    status_print = ""
                    if fi["status"] != "none":
                        status_print = " [ " + fi["status"].title() + " ]"
                    print("\n" + fi["name"] + status_print + "\n", end="")

                    longest_name_length = len(max(fi["moves"], key=len))
                    longest_type_length = 0
                    for m in fi["moves"]:
                        new_type_len = len(specific_moves.moves_dict[m]["type"])
                        longest_type_length = max(longest_type_length, new_type_len)
                    for num, m in enumerate(fi["moves"]):
                        pad0 = " " * (longest_name_length - len(m))
                        pad1 = " " + (" " * (longest_type_length - len(specific_moves.moves_dict[m]["type"])))
                        tv = (str(num), case_change(m), pad0, specific_moves.moves_dict[m]["type"].title(), pad1, str(fi["pps"][num]))
                        f_string_moves = f"{tv[0]}: {tv[1]} {tv[2]}-- {tv[3]}{tv[4]} -- PP: {tv[5]}"
                        print(f_string_moves)

                    selected_move = input("\n")

                    # Recall
                    if selected_move == "recall":
                        recall_return = moves.recall(fi, True)
                        #print("recall_return" + " : " + str(recall_return))
                        #print("fi[team_slot] : " + str(fi["team_slot"]))
                        if recall_return == fi["team_slot"]:
                            continue
                        if recall_return != fi["team_slot"]:
                            recall_next_f[index_f] = recall_return
                            break

                    # TODO: Make sure PP check is correct.
                    elif selected_move.isdigit() and int(selected_move) in range(0, 4):
                        #valid_switch = True
                        if fi["pps"][int(selected_move)] == 0:
                            print("\nThere's no PP left for this move!\n")
                        else:
                            fi["pps"][int(selected_move)] -= 1
                            selected_move = fi["moves"][int(selected_move)]
                    is_info_call = bool(re.search(r'[0-3][i,info,d,desc,description]', selected_move))
                    if is_info_call:
                        print("\n" + specific_moves.moves_dict[fi["moves"][int(selected_move[0])]]["description"] + "\n")
                fi["queued_move"] = selected_move
                print("\n[   " + case_change(selected_move) + "   ]\n")
                if selected_move != "protect": # Refresh Protect Counter
                    fi["count_protect"] = 0
                try:
                    pri = int(specific_moves.moves_dict[fi["queued_move"]]["priority"])
                except KeyError:
                    pri = 0
                if index_f == 0:
                    turn_priority["a"] = pri
                else:
                    turn_priority["b"] = pri

            goes_first = 'a'

            # Priority Check and Speed Check
            if turn_priority["a"] < turn_priority["b"]:
                goes_first = 'b'
            if turn_priority["a"] == turn_priority["b"]:
                speed_mult_a = moves.stage_multiplier_main_stats_dict[fighter_a["curr_stage_speed"]]
                speed_mult_b = moves.stage_multiplier_main_stats_dict[fighter_b["curr_stage_speed"]]
                if fighter_a["speed"] * speed_mult_a < fighter_b["speed"] * speed_mult_b:
                    goes_first = 'b'
                elif fighter_a["speed"] == fighter_b["speed"]:
                    if random.random() < 0.5:
                        goes_first = 'b'


            # Recall / Suspend System v3
            if goes_first == 'a':
                if fighter_a["queued_move"] == "recall":
                    fighter_a["queued_move"] = "blank"
                    return "recall", 1, recall_next_f, True
                if fighter_b["queued_move"] == "recall":
                    fighter_b["queued_move"] = "blank"
                    return "recall", 2, recall_next_f, True
            else:
                if fighter_b["queued_move"] == "recall":
                    fighter_b["queued_move"] = "blank"
                    return "recall", 2, recall_next_f, True
                if fighter_a["queued_move"] == "recall":
                    fighter_a["queued_move"] = "blank"
                    return "recall", 1, recall_next_f, True

            print("- - - - - - - - -")

            # U-turn Compatible System v3
            if goes_first == 'a':
                battle_over, swap_list[0] = do_turn(fighter_a, fighter_a["queued_move"], fighter_b)
                if swap_list[0] in range(len(fighter_a["team"])):
                    return "u-turn", 1, swap_list, False
                if not battle_over:
                    battle_over, swap_list[1] = do_turn(fighter_b, fighter_b["queued_move"], fighter_a)
                    if swap_list[1] in range(len(fighter_b["team"])):
                        return "u-turn", 2, swap_list, False
            else:
                battle_over, swap_list[1] = do_turn(fighter_b, fighter_b["queued_move"], fighter_a)
                if swap_list[1] in range(len(fighter_b["team"])):
                    return "u-turn", 2, swap_list, False
                if not battle_over:
                    battle_over, swap_list[0] = do_turn(fighter_a, fighter_a["queued_move"], fighter_b)
                    if swap_list[0] in range(len(fighter_a["team"])):
                        return "u-turn", 1, swap_list, False

        # Recall/Suspend System Continuation
        elif suspend_code in [1, 2]:
            if suspend_code == 1:
                if fighter_b["queued_move"] == "recall":
                    return "recall", 2, swap_list, True
                do_turn(fighter_b, fighter_b["queued_move"], fighter_a)
            elif suspend_code == 2:
                if fighter_a["queued_move"] == "recall":
                    return "recall", 1, swap_list, True
                do_turn(fighter_a, fighter_a["queued_move"], fighter_b)

            #suspend_code = 0
            #print("Doing normal return completion.")
            return "completion after suspend", 0, [0], True


        for fm in [fighter_a, fighter_b]:
            fm["previous_move"] = fm["queued_move"]
        print("- - - - - - - - -")


    #TODO: Rework the category 5 check so that it factors in whether a hit actually occurred.
    if fighter_a["curr_hp"] > 0 >= fighter_b["curr_hp"]:
        moves.ability_check_category_5(fighter_a, fighter_a["queued_move"], fighter_b)
        fighter_b["koed"] = True
        return "fighter_b_defeated", 0, [0]
    if fighter_b["curr_hp"] > 0 >= fighter_a["curr_hp"]:
        moves.ability_check_category_5(fighter_b, fighter_b["queued_move"], fighter_a)
        fighter_a["koed"] = True
        return "fighter_a_defeated", 0, [0]
    if fighter_a["curr_hp"] == fighter_b["curr_hp"] == 0: # Tie Breakers
        for index,f in enumerate([fighter_a, fighter_b]):
            if "sd_counter_win" in f and f["sd_counter_win"] is True:
                f["defeated_opponent"] = True
                f[1-index]["koed"] = True
        return "fighter_both_defeated", 0, [0]

    if (fighter_a["curr_hp"] > 0 and fighter_b["curr_hp"] > 0):
        check_round_end(fighter_a, fighter_b) # Poison check happens here.


    return "normal_completion", 0, [0]



def determine_stats(f):
    '''
    Uses the formulas to convert the base stats, level, EVs, and IVs into the actual stats.
    '''
    # HP
    if f["name"].lower() != "shedinja":
        f["hp"] = 2 * f["base_hp"] + f["iv_hp"]
        f["hp"] += f["ev_hp"] * 0.25
        f["hp"] *= f["level"]
        f["hp"] /= 100
        f["hp"] += f["level"] + 10
        f["hp"] = int(f["hp"])
    else:
        f["hp"] = 1
    f["curr_hp"] = int(f["hp"])

    # All Other Stats
    # Default to Serious nature if the nature is undefined.
    try:
        up_stat = moves.natures_dict[f["nature"]]["up"]
        down_stat = moves.natures_dict[f["nature"]]["down"]
    except KeyError:
        up_stat = moves.natures_dict["serious"]["up"]
        down_stat = moves.natures_dict["serious"]["down"]

    nature_multiplier = 0

    for stat in ["phy_att", "phy_def", "spec_att", "spec_def", "speed"]:
        if up_stat == stat and down_stat != stat: # Neutral natures have cancelling ups and downs.
            nature_multiplier = 1.10
        elif down_stat == stat:
            nature_multiplier = 0.9
        else:
            nature_multiplier = 1.0
        s = 2 * f["base_"+stat] + f["iv_"+stat] + f["ev_"+stat]
        s *= f["level"]
        s /= 100
        s += 5
        s *= nature_multiplier
        f[stat] = int(s)

def reset_stat_changes(fr):
    for s in [
        "curr_stage_phy_att",
        "curr_stage_phy_def",
        "curr_stage_spec_att",
        "curr_stage_spec_def",
        "curr_stage_speed",
        "curr_stage_accuracy",
        "curr_stage_evasion"
    ]:
        fr[s] = 0

def store_stat_changes(fr):
    '''
    Returns list of stat changes and substitute status
    '''
    changes = []
    for s in [
        "curr_stage_phy_att",
        "curr_stage_phy_def",
        "curr_stage_spec_att",
        "curr_stage_spec_def",
        "curr_stage_speed",
        "curr_stage_accuracy",
        "curr_stage_evasion"
    ]:
        changes.append(s)
        changes.append(fr["substituted"])
        changes.append(fr["substitute_hp"])
    return changes

def apply_baton_pass(fr, b):
    fr["curr_stage_phy_att"] = b[0]
    fr["curr_stage_phy_def"] = b[1]
    fr["curr_stage_spec_att"] = b[2]
    fr["curr_stage_spec_def"] = b[3]
    fr["curr_stage_speed"] = b[4]
    fr["curr_stage_accuracy"] = b[5]
    fr["curr_stage_evasion"] = b[6]
    fr["substituted"] = b[7]
    fr["substitute_hp"] = b[8]

def reset_changes_for_recall(fr):
    reset_stat_changes(fr)
    for s in [
        "used_entry_ability",
        "infatuated",
        "confused",
        "state_protect"
    ]:
        fr[s] = False
    for s in moves.single_use_move_bool_set:
        fr[s] = False
    fr["count_protect"] = 0
    for s in [
        fr["queued_move"],
        fr["previous_move"]
    ]:
        fr[s] = "blank"
    return fr

def debug_print(fighter_a, fighter_b):
    print("\n-- Fighters' Stats: --\n")
    for f in [fighter_a, fighter_b]:
        print(f["name"])
        for s in ["hp","phy_att","phy_def","spec_att","spec_def","speed"]:
            print(s + ": " + str(f[s]))
        print()


def select_next_fighter(team, team_key, longest_name_length):
    print(f"Select the next fighter for {team_key}:")
    while not valid_pick:
        for i, f in enumerate(team):
            fighter_name = f["name"]
            pad_length = 3 + longest_name_length - len(fighter_name)
            suffix = "" if not f["koed"] else "  " * pad_length + " [Fainted]"
            print(f"{i}: {fighter_name}{suffix}")
        choice = input("\n")
        try:
            if not team[int(choice)]["koed"]:
                next_fighter[team_key] = int(choice)
                break
            print(f"{choice}: {team[int(choice)]['name']} has fainted!")
        except (IndexError, ValueError):
            print("Fighter selection is not valid.")

def build_team(teams, roster, selected_team_number, name):
    built_team = []
    for ft in teams[selected_team_number]:
        for idf, info in roster.items():
            if info.get("name") == ft:
                built_team.append(roster[idf].copy())
    for slot, ft in enumerate(built_team):
        ft["team_slot"] = slot
        ft["team"] = built_team
    return built_team


### Start of the part that runs. ###

BATTLE_CAN_HAPPEN = False
roster = {}

if os.path.isfile("fighters.json"):
    with open("fighters.json", "r", encoding="UTF-8") as fighter_file:
        fighter_data = json.load(fighter_file)
        for fighter in fighter_data["fighters"]:

            fighter_temp = {}
            for key, value in fighter.items():
                fighter_temp[key] = value
            # For values not declared in the character JSON
            fighter_temp["curr_stage_phy_att"] = 0
            fighter_temp["curr_stage_phy_def"] = 0
            fighter_temp["curr_stage_spec_att"] = 0
            fighter_temp["curr_stage_spec_def"] = 0
            fighter_temp["curr_stage_speed"] = 0
            fighter_temp["curr_stage_accuracy"] = 0
            fighter_temp["curr_stage_evasion"] = 0
            fighter_temp["state_protect"] = False
            fighter_temp["state_ability_activated"] = False
            fighter_temp["status"] = "none"
            fighter_temp["badly_poisoned_level"] = 0
            fighter_temp["badly_poisoned"] = False
            fighter_temp["confused"] = False
            fighter_temp["infatuated"] = False
            fighter_temp["queued_move"] = "blank"
            fighter_temp["previous_move"] = "blank"
            fighter_temp["substituted"] = False
            fighter_temp["substitute_hp"] = 0
            fighter_temp["count_protect"] = 0
            fighter_temp["hp"] = 0
            fighter_temp["phy_att"] = 0
            fighter_temp["phy_def"] = 0
            fighter_temp["spec_att"] = 0
            fighter_temp["spec_def"] = 0
            fighter_temp["speed"] = 0
            fighter_temp["koed"] = False
            fighter_temp["used_entry_ability"] = False
            for m in moves.single_use_move_bool_set:
                fighter_temp[m] = False
            determine_stats(fighter_temp)

            if not fighter_temp["ability"] in abilities.abilities_dict:
                fighter_temp["ability"] = "undefined ability"


            # Start the moves with the pp from the moves dict.
            for pp, mv in zip(["pp_0", "pp_1", "pp_2", "pp_3"], \
                              ["move_0", "move_1", "move_2", "move_3"]):

                # If the move is undefined, use "undefined move".
                try:
                    fighter_temp[mv] = specific_moves.moves_dict[fighter_temp[mv]]["name"]
                except KeyError:
                    fighter_temp[mv] = "undefined move"

                # If the pp is undefined, give it 10 pp.
                try:
                    fighter_temp[pp] = specific_moves.moves_dict[fighter_temp[mv]]["pp"]
                except KeyError:
                    fighter_temp[pp] = 10

            fighter_temp["moves"] = \
                [fighter_temp["move_0"],fighter_temp["move_1"],\
                 fighter_temp["move_2"],fighter_temp["move_3"]]
            fighter_temp["pps"] = \
                [fighter_temp["pp_0"],fighter_temp["pp_1"],\
                 fighter_temp["pp_2"],fighter_temp["pp_3"]]

            roster[fighter_temp["id"]] = fighter_temp
        if fighter_data:
            BATTLE_CAN_HAPPEN = True

if BATTLE_CAN_HAPPEN:

    teams = {}
    team_a = {}
    team_b = {}

    team_select_a = 0
    team_select_b = 1

    # New: Loading teams from JSON
    if os.path.isfile("teams.json"):
        with open("teams.json", "r", encoding="UTF-8") as team_file:
            team_data = json.load(team_file)


            # make a list with the available team members
            for team in team_data["teams"]:
                members = [member for key, member in team.items() if key.startswith("fighter_")]
                teams[team["id"]] = members

            team_a["team"] = build_team(teams, roster, team_select_a, "team_a")
            team_a["name"] = "team_a"
            team_b["team"] = build_team(teams, roster, team_select_b, "team_b")
            team_b["name"] = "team_b"

            print("Food Fight!")
            print("============")
            print("TEAM A:")
            for fighter in team_a["team"]:
                print(fighter["name"])
            print()
            print("TEAM B:")
            for fighter in team_b["team"]:
                print(fighter["name"])
            print("============")


    # debugging zone
    #sys.exit()
    ####

    select_a = 99999
    select_b = 99999

    defeated_a = False
    defeated_b = False
    valid_pick = False

    longest_name_length_a = 0
    longest_name_length_b = 0
    for f in team_a["team"]:
        if len(f["name"]) > longest_name_length_a:
            longest_name_a = f["name"]
    for f in team_b["team"]:
        if len(f["name"]) > longest_name_length_b:
            longest_name_b = f["name"]

    return_code = "none"
    next_fighter = {"team_a" : 0, "team_b" : 0}


    while defeated_a is False and defeated_b is False:
        if return_code in ["fighter_a_defeated", "both_defeated"]:
            select_next_fighter(team_a["team"], "team_a", longest_name_length_a)
        if return_code in ["fighter_b_defeated", "both_defeated"]:
            select_next_fighter(team_b["team"], "team_b", longest_name_length_b)

        print("<<< " + \
              team_a["team"][next_fighter["team_a"]]["name"] + " vs " + team_b["team"][next_fighter["team_b"]]["name"] + " >>>")
        check_print_hp(team_a["team"][next_fighter["team_a"]], team_b["team"][next_fighter["team_b"]])


        ## Battle - First Iteration
        battle_output = do_battle(team_a["team"][next_fighter["team_a"]], team_b["team"][next_fighter["team_b"]], 0, [10, 10])
        #print("battle_output iteration 1: " + str(battle_output))

        ### First Recall
        if battle_output[0] == "recall" or battle_output[0] == "u-turn": # TODO: validate that the stats are indeed reset
            if battle_output[1] == 1:
                team_a["team"][next_fighter["team_a"]] = reset_changes_for_recall(team_a["team"][next_fighter["team_a"]])
                next_fighter["team_a"] = battle_output[2][0]
                print("Team A sent out " + team_a["team"][int(battle_output[2][0])]["name"] + "!")
            elif battle_output[1] == 2:
                team_b["team"][next_fighter["team_b"]] = reset_changes_for_recall(team_b["team"][next_fighter["team_b"]])
                next_fighter["team_b"] = battle_output[2][1]
                print("Team B sent out " + team_b["team"][int(battle_output[2][1])]["name"] + "!")


            ### Second Battle Iteration - Should happen only if both recall in the same turn.
            battle_output = do_battle(team_a["team"][next_fighter["team_a"]], team_b["team"][next_fighter["team_b"]], battle_output[1], battle_output[2])
            if battle_output[0] == "recall" or battle_output[0] == "u-turn": # TODO: validate that the stats are indeed reset
                if battle_output[1] == 1:
                    team_a["team"][next_fighter["team_a"]] = reset_changes_for_recall(team_a["team"][next_fighter["team_a"]])
                    next_fighter["team_a"] = battle_output[2][0]
                    print("Team A sent out " + team_a["team"][int(battle_output[2][0])]["name"] + "!")
                elif battle_output[1] == 2:
                    team_b["team"][next_fighter["team_b"]] = reset_changes_for_recall(team_b["team"][next_fighter["team_b"]])
                    next_fighter["team_b"] = battle_output[2][1]
                    print("Team B sent out " + team_b["team"][int(battle_output[2][1])]["name"] + "!")


        if battle_output[0] == "fighter_both_defeated": #experimental
            if "sd_counter_win" in team_a["team"][next_fighter["team_a"]] and team_a["team"][next_fighter["team_a"]]["sd_counter_win"]:
                print("Player 1 wins!")
            else:
                print("Player 2 wins!")
            defeated_a = True
            defeated_b = True

        if all(f["koed"] for f in team_a["team"]):
            print("Player 2 wins!")
            break
        if all(f["koed"] for f in team_b["team"]):
            print("Player 1 wins!")
            break


        return_code = battle_output[0]

    print("\n--------------\n")