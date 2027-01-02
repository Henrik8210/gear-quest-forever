"""Scorer rules from .cursor/rules/forever-scoring.mdc, run on pipeline/scripts/score.py.

Run: python -m unittest discover -s tests/pipeline -v
"""
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "pipeline" / "scripts"))
import score  # noqa: E402

BASE = {"sta": 1.0, "health": 0.1, "hp5": 0.5, "armor": 0.01, "int": 0.4, "spi": 0.2,
        "mp5": 0.3, "mana": 0.02, "agi": 1.0, "str": 0.5, "hit": 2.0, "crit": 1.5, "sp": 0.8}


class LevelingWeights(unittest.TestCase):
    def test_sheet_row_is_the_score_at_every_level(self):
        for level in (1, 22, 59, 60, 70):
            w = score.weights_at_level(BASE, level)
            self.assertEqual(w, BASE, msg=f"level {level} must keep the sheet row")
            self.assertIsNot(w, BASE)

    def test_base_row_is_not_changed(self):
        before = dict(BASE)
        score.weights_at_level(BASE, 30)
        self.assertEqual(BASE, before)

    def test_level_60_reads_the_sixty_table(self):
        self.assertIs(score.spec_row("MAGE", "arcane", 59), score.W["MAGE"]["arcane"])
        self.assertIs(score.spec_row("MAGE", "arcane", 60), score.W60["MAGE"]["arcane"])


class SameNameTwin(unittest.TestCase):
    def test_higher_token_replaces_the_crafted_copy(self):
        craft = (8.62, {"id": 273889, "name": "Grovekeeper Mitts"})
        token = (10.07, {"id": 280997, "name": "Grovekeeper Mitts"})
        other = (9.0, {"id": 1, "name": "Other Gloves"})
        kept = score.prefer_higher_same_name([craft], [token, other, craft])
        self.assertEqual([r[1]["id"] for r in kept], [280997])

    def test_the_higher_piece_already_kept_stays(self):
        craft = (8.62, {"id": 273889, "name": "Grovekeeper Mitts"})
        token = (10.07, {"id": 280997, "name": "Grovekeeper Mitts"})
        kept = score.prefer_higher_same_name([token], [token, craft])
        self.assertEqual([r[1]["id"] for r in kept], [280997])

    def test_a_higher_replacement_moves_up_the_list(self):
        shield = (7.11, {"id": 12021, "name": "Shieldplate Sabatons", "quality": 3})
        world = (7.1, {"id": 10192, "name": "Crusader's Boots", "quality": 2})
        craft = (7.75, {"id": 250507, "name": "Crusader's Boots", "quality": 3})
        kept = score.prefer_higher_same_name([shield, world], [craft, shield, world])
        self.assertEqual([r[1]["id"] for r in kept], [250507, 12021])

    def test_same_name_sort_does_not_drop_the_paired_one_hand(self):
        staff = (314.8, {"id": 266153, "name": "Taldramir", "inv": 17, "slot": "TwoHand", "kind": "Staff"})
        other = (309.0, {"id": 266152, "name": "Bough", "inv": 17, "slot": "TwoHand", "kind": "Staff"})
        one = (244.5, {"id": 278223, "name": "Fang", "inv": 21, "slot": "MainHand", "kind": "Mace1H", "cls": 2})
        paired = score.pair_weapon_styles([staff, other, one])
        kept = score.prefer_higher_same_name(paired, [staff, other, one])
        kept = score.pair_weapon_styles(kept)
        self.assertEqual([r[1]["id"] for r in kept], [266153, 278223, 266152])


class TierSpecLock(unittest.TestCase):
    def test_restoration_druid_keeps_handguards(self):
        handguards = {"id": 280965, "itemset": 2112}
        mitts = {"id": 280997, "itemset": 2115}
        self.assertTrue(score.tier_spec_ok(handguards, "DRUID", "restoration"))
        self.assertFalse(score.tier_spec_ok(mitts, "DRUID", "restoration"))
        self.assertTrue(score.tier_spec_ok(mitts, "DRUID", "feral"))

    def test_crafted_copy_follows_the_token_set(self):
        craft = {"id": 273893, "itemset": 2112}
        self.assertTrue(score.tier_spec_ok(craft, "DRUID", "restoration"))
        self.assertFalse(score.tier_spec_ok(craft, "DRUID", "feral"))

    def test_shaman_versions_stay_on_their_specs(self):
        healer = {"id": 280949, "itemset": 2109}
        storm = {"id": 280958, "itemset": 2111}
        rage = {"id": 280956, "itemset": 2110}
        self.assertTrue(score.tier_spec_ok(healer, "SHAMAN", "restoration"))
        self.assertFalse(score.tier_spec_ok(storm, "SHAMAN", "restoration"))
        self.assertTrue(score.tier_spec_ok(storm, "SHAMAN", "elemental"))
        self.assertTrue(score.tier_spec_ok(rage, "SHAMAN", "enhancement"))
        self.assertTrue(score.tier_spec_ok(rage, "SHAMAN", "enhancement_tank"))
        self.assertFalse(score.tier_spec_ok(rage, "SHAMAN", "elemental"))

    def test_dungeon_set_versions_are_locked_by_id(self):
        healer = {"id": 226784, "itemset": 1667}
        caster = {"id": 226777, "itemset": 1667}
        self.assertTrue(score.tier_spec_ok(healer, "DRUID", "restoration"))
        self.assertFalse(score.tier_spec_ok(caster, "DRUID", "restoration"))
        self.assertTrue(score.tier_spec_ok(caster, "DRUID", "balance"))


class SetNameLock(unittest.TestCase):
    def test_redemption_staff_is_not_the_paladin_set(self):
        self.assertIsNone(score.family_class_lock("Redemption", 61))

    def test_redemption_armor_stays_paladin(self):
        self.assertEqual(score.family_class_lock("Redemption Headpiece", 60), {"PALADIN"})

    def test_beastmaster_apostrophe_stays_hunter(self):
        self.assertEqual(score.family_class_lock("Beastmaster's Cap", 60), {"HUNTER"})

    def test_conqueror_armor_stays_warrior(self):
        self.assertEqual(score.family_class_lock("Conqueror's Crown", 81, "Head"), {"WARRIOR"})

    def test_conqueror_pendant_is_not_the_warrior_set(self):
        self.assertIsNone(score.family_class_lock("Conqueror's Pendant", 58, "Neck"))
        self.assertIsNone(score.family_class_lock("Conqueror's Medallion", 58, "Neck"))


class ForeverStats(unittest.TestCase):
    def test_damage_done_folds_into_spell_power_once(self):
        out = score.forever_stats({"heal": 20, "damageDone": 20})
        self.assertEqual(out["sp"], 20)
        self.assertEqual(out["damageDone"], 0)
        self.assertEqual(out["heal"], 20)
        again = score.forever_stats(out)
        self.assertEqual(again["sp"], 20, "a second pass must not count damageDone twice")

    def test_unequal_healing_and_damage_stay_apart(self):
        out = score.forever_stats({"heal": 48, "damageDone": 16})
        self.assertEqual(out["heal"], 48)
        self.assertEqual(out["sp"], 16)

    def test_heal_only_line_grants_a_third_as_spell_power(self):
        out = score.forever_stats({"heal": 30})
        self.assertAlmostEqual(out["sp_from_heal"], 10.0)

    def test_tbc_ratings_fold_into_one_hit_and_crit(self):
        out = score.forever_stats({"spellHit": 1, "hitRanged": 2, "spellCrit": 3, "expertise": 9})
        self.assertEqual(out.get("hit") or 0, 0)
        self.assertEqual(out["hitRanged"], 2)
        self.assertEqual(out["spellHit"], 1)
        self.assertEqual(out["crit"], 3)
        self.assertEqual(out["expertise"], 9)

    def test_ranged_hit_weight_is_hunter_only(self):
        weights = score.W
        self.assertEqual(weights["HUNTER"]["beast_mastery"]["weights"]["hitRanged"], 9.25)
        self.assertEqual(weights["HUNTER"]["marksmanship"]["weights"]["hitRanged"], 9.25)
        self.assertEqual(weights["HUNTER"]["survival"]["weights"]["hitRanged"], 9.25)
        self.assertEqual(weights["WARRIOR"]["arms"]["weights"]["hitRanged"], 0)
        weights60 = score.W60
        self.assertEqual(weights60["HUNTER"]["beast_mastery"]["weights"]["hitRanged"], 9.25)
        self.assertEqual(weights60["HUNTER"]["marksmanship"]["weights"]["hitRanged"], 9.25)
        self.assertEqual(weights60["HUNTER"]["survival"]["weights"]["hitRanged"], 9.25)
        self.assertEqual(weights60["PALADIN"]["retribution"]["weights"]["hitRanged"], 0)
        for table in (weights, weights60):
            for cls, specs in table.items():
                if cls == "_meta" or not isinstance(specs, dict):
                    continue
                for spec, row in specs.items():
                    if not isinstance(row, dict) or "weights" not in row:
                        continue
                    value = row["weights"]["hitRanged"]
                    if cls == "HUNTER":
                        self.assertGreater(value, 0, msg=f"{cls} {spec}")
                    else:
                        self.assertEqual(value, 0, msg=f"{cls} {spec}")

    def test_spell_hit_weight_is_the_caster_hit_and_zero_elsewhere(self):
        weights = score.W
        self.assertEqual(weights["PRIEST"]["shadow"]["weights"]["spellHit"], weights["PRIEST"]["shadow"]["weights"]["hit"])
        self.assertEqual(weights["SHAMAN"]["elemental"]["weights"]["spellHit"], 6.25)
        self.assertEqual(weights["SHAMAN"]["enhancement"]["weights"]["spellHit"], 0)
        self.assertEqual(weights["PALADIN"]["holy"]["weights"]["spellHit"], 0)
        self.assertNotIn("levelling_1_9", weights["MAGE"])
        self.assertNotIn("levelling_1_9", weights["PRIEST"])
        weights60 = score.W60
        self.assertEqual(weights60["SHAMAN"]["elemental"]["weights"]["spellHit"], 6.25)
        self.assertEqual(weights60["SHAMAN"]["enhancement"]["weights"]["spellHit"], 0)
        self.assertNotIn("levelling_1_9", weights60["SHAMAN"])


class JackpotRoll(unittest.TestCase):
    ITEM = "999999901"

    def setUp(self):
        self.saved = score.rand.get(self.ITEM)
        self.saved_policy = score.ROLL_POLICY
        score.rand[self.ITEM] = [
            {"suffix": "of Agility", "chance": 9.5, "stats": {"agi": 7}, "statsMin": {"agi": 6}},
            {"suffix": "of Stamina", "chance": 50.0, "stats": {"sta": 2}, "statsMin": {"sta": 1}},
        ]

    def tearDown(self):
        score.ROLL_POLICY = self.saved_policy
        if self.saved is None:
            score.rand.pop(self.ITEM, None)
        else:
            score.rand[self.ITEM] = self.saved

    def test_policy_is_best_roll(self):
        self.assertEqual(score.ROLL_POLICY, "bestRoll")

    def test_ranks_on_the_top_of_the_best_suffix(self):
        item = {"id": int(self.ITEM), "stats": {"agi": 3}}
        result = score.best_variant(item, {"agi": 1.0, "sta": 1.0}, 22, None)
        total, suffix, chance = result[0], result[1], result[2]
        self.assertAlmostEqual(total, 10.0, msg="3 base agility + the +7 jackpot")
        self.assertEqual(suffix, "of Agility")
        self.assertEqual(chance, 9.5, "a slim chance is kept as a hint and does not bury the roll")
        self.assertEqual(result[6], "+6-7 Agility", "the hunt shows the range, not just the top")

    def test_a_roll_worse_than_the_base_is_not_a_variant(self):
        item = {"id": int(self.ITEM), "stats": {"agi": 3}}
        result = score.best_variant(item, {"int": 1.0}, 22, None)
        self.assertIsNone(result[1])


class HunterWeaponRoute(unittest.TestCase):
    def test_dual_wield_pair_uses_off_hand_list(self):
        """After Dual Wield, the hunter pair is the best two off-hand weapons."""
        mh_only_2h = [(20.0, {"id": 1, "cls": 2, "inv": 17})]
        oh_swords = [
            (12.0, {"id": 2, "cls": 2, "inv": 13}),
            (11.0, {"id": 3, "cls": 2, "inv": 13}),
        ]
        per = {
            ("Alliance", 30, "MainHand"): mh_only_2h,
            ("Alliance", 30, "SecondaryHand"): oh_swords,
        }
        rt = score.route_for(per, "Alliance", 30, "HUNTER", 20)
        self.assertEqual(rt[0], "onehand")
        self.assertEqual(rt[1], 20.0)
        self.assertEqual(rt[2], 23.0)


class HunterHands(unittest.TestCase):
    def test_off_hand_weapon_stays_on_the_hunter_off_hand(self):
        dagger = {"id": 18392, "cls": 2, "slot": "OffHand", "inv": 22, "kind": "Dagger"}
        one = {"id": 17068, "cls": 2, "slot": "OneHand", "inv": 13, "kind": "Axe1H"}
        main = {"id": 1728, "cls": 2, "slot": "MainHand", "inv": 21, "kind": "Sword1H"}
        self.assertTrue(score.is_offhand_only(dagger))
        self.assertFalse(score.slot_rejects_item(dagger, "SecondaryHand", "HUNTER", "survival", 60, 20, False))
        self.assertTrue(score.slot_rejects_item(dagger, "MainHand", "HUNTER", "survival", 60, 20, False))
        self.assertFalse(score.slot_rejects_item(one, "MainHand", "HUNTER", "survival", 60, 20, False))
        self.assertFalse(score.slot_rejects_item(one, "SecondaryHand", "HUNTER", "survival", 60, 20, False))
        self.assertTrue(score.slot_rejects_item(main, "SecondaryHand", "HUNTER", "survival", 60, 20, False))
        self.assertTrue(score.hunter_main_one_hand(one, 60, 20))

    def test_alliance_bullseye_shares_the_recurve_page_place(self):
        places = score.guide_page_places("HUNTER", "beast_mastery", "Ranged")
        self.assertEqual(places.get(272594), 1)
        self.assertEqual(places.get(272841), 1)
        marks = score.guide_page_places("HUNTER", "marksmanship", "Ranged")
        self.assertEqual(marks.get(272594), 3)
        self.assertEqual(marks.get(272841), 3)

    def test_survival_off_hand_guide_pieces_keep_the_main_hand_place(self):
        main = score.guide_slot_ids("HUNTER", "survival", "MainHand")
        off = score.guide_slot_ids("HUNTER", "survival", "SecondaryHand")
        self.assertNotIn(18392, main)
        self.assertNotIn(18202, main)
        self.assertIn(18392, off)
        self.assertIn(18202, off)
        places = score.guide_page_places("HUNTER", "survival", "SecondaryHand")
        self.assertEqual(places.get(18392), 2)
        self.assertEqual(places.get(18202), 3)

    def test_a_guide_off_hand_weapon_stays_past_the_shared_cap(self):
        main = {
            "faction": "Alliance", "slot": "MainHand", "lo": 60, "hi": 60,
            "picks": [
                {"id": 1000 + i, "name": "Main %d" % i, "score": 800 - i, "hand": "two", "dps": 50}
                for i in range(30)
            ],
        }
        off = {
            "faction": "Alliance", "slot": "SecondaryHand", "lo": 60, "hi": 60,
            "picks": [
                {"id": 2000 + i, "name": "Off %d" % i, "score": 700 - i, "hand": "one", "dps": 40}
                for i in range(10)
            ] + [{
                "id": 18392, "name": "Distracting Dagger", "score": 411.3,
                "hand": "off", "dps": 40.77, "guidePlace": 2,
            }],
        }
        kept = score.cap_weapon_bands([main, off])
        off_ids = [p["id"] for band in kept if band["slot"] == "SecondaryHand" for p in band["picks"]]
        self.assertIn(18392, off_ids)

    def test_survival_main_hand_ranks_the_pair_against_a_two_hander(self):
        two = (723.9, {"id": 278217, "name": "Wyr'raendor", "quality": 4, "inv": 17, "slot": "TwoHand", "kind": "Axe2H", "cls": 2})
        rift = (565.7, {"id": 278665, "name": "Riftbite", "quality": 4, "inv": 13, "slot": "OneHand", "kind": "Axe1H", "cls": 2})
        death = (562.17, {"id": 17068, "name": "Deathbringer", "quality": 4, "inv": 13, "slot": "OneHand", "kind": "Axe1H", "cls": 2})
        teebu = (517.9, {"id": 1728, "name": "Teebu's Blazing Longsword", "quality": 4, "inv": 21, "slot": "MainHand", "kind": "Sword1H", "cls": 2})
        off = [rift, death]
        ranked = score.rank_survival_mainhand([two, death, rift, teebu], off)
        # Teebu is Main Hand, so it is a one-hander and pairs with Riftbite.
        self.assertEqual([r[1]["id"] for r in ranked], [278665, 17068, 1728, 278217])
        self.assertEqual(ranked[0][0], 565.7)
        self.assertFalse(score.hunter_pairs_one_hand(19))
        self.assertTrue(score.hunter_pairs_one_hand(20))

    def test_survival_pair_skips_another_choice_from_the_same_quest(self):
        def weapon(iid, name):
            return {"id": iid, "name": name, "quality": 3, "inv": 13, "slot": "OneHand", "kind": "Dagger", "cls": 2}
        menace = (322.37, weapon(6831, "Black Menace"))
        serenity = (300.98, weapon(6829, "Sword of Serenity"))
        ziggler = (273.58, weapon(8006, "The Ziggler"))
        off = [menace, serenity, ziggler]
        self.assertEqual(score.hunter_offhand_partner_score(menace[1], off), 273.58)
        self.assertEqual(score.hunter_offhand_partner_score(ziggler[1], off), 322.37)
        picks = [{"id": r[1]["id"], "score": r[0], "hand": "one"} for r in off]
        self.assertAlmostEqual(score._pick_pair_score(picks[1], picks), 300.98 + 273.58)

    def test_a_hunter_weapon_band_does_not_cross_dual_wield(self):
        axe = {"id": 17068, "name": "Deathbringer", "quality": 4, "inv": 13,
               "slot": "OneHand", "kind": "Axe1H", "cls": 2, "rlvl": 55}
        per = {("Alliance", lv, "MainHand"): [(10.0, axe, None)] for lv in range(18, 23)}
        hunter = score.collapse(per, ("Alliance",), ["MainHand"], range(18, 23), cls="HUNTER")
        warrior = score.collapse(per, ("Alliance",), ["MainHand"], range(18, 23), cls="WARRIOR")
        self.assertEqual([(b[2], b[3]) for b in hunter], [(18, 19), (20, 22)])
        self.assertEqual([(b[2], b[3]) for b in warrior], [(18, 22)])

    def test_survival_cap_keeps_the_pair_winner_on_the_main_hand(self):
        main = {
            "faction": "Alliance", "slot": "MainHand", "lo": 60, "hi": 60,
            "picks": [
                {"id": 1000 + i, "name": "Two %d" % i, "score": 800 - i, "hand": "two", "dps": 50}
                for i in range(30)
            ] + [
                {"id": 278665, "name": "Riftbite", "score": 565.7, "hand": "one", "dps": 51.67},
                {"id": 17068, "name": "Deathbringer", "score": 562.17, "hand": "one", "dps": 50},
            ],
        }
        off = {
            "faction": "Alliance", "slot": "SecondaryHand", "lo": 60, "hi": 60,
            "picks": [
                {"id": 278665, "name": "Riftbite", "score": 565.7, "hand": "one", "dps": 51.67},
                {"id": 17068, "name": "Deathbringer", "score": 562.17, "hand": "one", "dps": 50},
            ],
        }
        kept = score.cap_weapon_bands([main, off], cls="HUNTER", spec="survival")
        main_ids = [p["id"] for band in kept if band["slot"] == "MainHand" for p in band["picks"]]
        self.assertIn(278665, main_ids)
        self.assertIn(17068, main_ids)
        self.assertIn(1000, main_ids)
        self.assertIn(1001, main_ids)
        off_ids = [p["id"] for band in kept if band["slot"] == "SecondaryHand" for p in band["picks"]]
        self.assertGreaterEqual(len(off_ids), 2)

    def test_survival_pair_rank_puts_a_late_main_hand_one_hander_back(self):
        # A guide insert can place Teebu by its piece score, after the two-handers.
        main = {
            "faction": "Alliance", "slot": "MainHand", "lo": 60, "hi": 60,
            "picks": [
                {"id": 278665, "name": "Riftbite", "score": 565.7, "hand": "one", "dps": 51.67, "q": 4},
                {"id": 278217, "name": "Wyr'raendor", "score": 723.9, "hand": "two", "dps": 60, "q": 4},
                {"id": 1728, "name": "Teebu's Blazing Longsword", "score": 517.9, "hand": "main", "dps": 45, "q": 4},
            ],
        }
        off = {
            "faction": "Alliance", "slot": "SecondaryHand", "lo": 60, "hi": 60,
            "picks": [
                {"id": 278665, "name": "Riftbite", "score": 565.7, "hand": "one", "dps": 51.67, "q": 4},
                {"id": 17068, "name": "Deathbringer", "score": 562.17, "hand": "one", "dps": 50, "q": 4},
            ],
        }
        ranked = score.cap_weapon_bands([main, off], cls="HUNTER", spec="survival")
        main_ids = [p["id"] for band in ranked if band["slot"] == "MainHand" for p in band["picks"]]
        self.assertEqual(main_ids, [278665, 1728, 278217])


class LaterBandsAndFactionZones(unittest.TestCase):
    def test_viable_depth_constants(self):
        self.assertEqual(score.VIABLE_SHARE, 0.25)
        self.assertEqual(score.VIABLE_LATER, 30)
        self.assertEqual(score.VIABLE_KEEP, 40)
        self.assertIn("The Barrens", score.HORDE_ZONES)

    def test_barrens_zone_does_not_decide_a_quest_drop_or_rare(self):
        prof = score.ARMOR_PROF["MAGE"]
        saved_src = {}
        saved_quest = {}

        def add(iid, source):
            key = str(iid)
            saved_src[key] = score.srcs.get(key)
            score.srcs[key] = source

        cases = {
            990001: {"obtainable": True, "sourceType": "world_drop", "zone": "The Barrens"},
            990002: {"obtainable": True, "sourceType": "rare_npc", "zone": "The Barrens"},
            990003: {"obtainable": True, "sourceType": "quest_reward", "zone": "The Barrens"},
            990004: {"obtainable": True, "sourceType": "vendor", "zone": "The Barrens", "npc": "Halija Whitestrider"},
            990005: {"obtainable": True, "sourceType": "vendor", "zone": "The Barrens", "npc": "Grazlix"},
            990006: {"obtainable": True, "sourceType": "profession", "zone": "The Barrens", "npc": "A Barrens Trainer"},
            990007: {"obtainable": True, "sourceType": "profession", "zone": None, "npc": None},
            990008: {"obtainable": True, "sourceType": "world_drop", "zone": "Elwynn Forest"},
            990009: {"obtainable": True, "sourceType": "vendor", "zone": "Elwynn Forest", "npc": "Kurran Steele"},
            990010: {"obtainable": True, "sourceType": "quest_reward", "zone": "Elwynn Forest"},
        }
        try:
            for iid, source in cases.items():
                add(iid, source)
            saved_quest[990003] = score.QUEST_FACTION.get(990003)
            item = {
                "id": 0, "name": "Probe", "allowClass": -1, "allowRace": -1,
                "rlvl": 1, "ilvl": 10, "cls": 4, "kind": "Cloth", "slot": "Chest",
                "inv": 5, "reqRep": [],
            }
            both = dict(item)
            both["id"] = 990003
            self.assertTrue(score.eligible(dict(item, id=990001), "MAGE", "affliction", 20, "Alliance", prof, set()))
            self.assertTrue(score.eligible(dict(item, id=990002), "MAGE", "affliction", 20, "Alliance", prof, set()))
            self.assertTrue(score.eligible(both, "MAGE", "affliction", 20, "Alliance", prof, set()))
            score.QUEST_FACTION[990003] = "Horde"
            self.assertFalse(score.eligible(both, "MAGE", "affliction", 20, "Alliance", prof, set()))
            self.assertTrue(score.eligible(both, "MAGE", "affliction", 20, "Horde", prof, set()))
            self.assertFalse(score.eligible(dict(item, id=990004), "MAGE", "affliction", 20, "Alliance", prof, set()))
            self.assertTrue(score.eligible(dict(item, id=990004), "MAGE", "affliction", 20, "Horde", prof, set()))
            self.assertTrue(score.eligible(dict(item, id=990005), "MAGE", "affliction", 20, "Alliance", prof, set()))
            self.assertFalse(score.eligible(dict(item, id=990006), "MAGE", "affliction", 20, "Alliance", prof, set()))
            self.assertTrue(score.eligible(dict(item, id=990007), "MAGE", "affliction", 20, "Alliance", prof, set()))
            self.assertTrue(score.eligible(dict(item, id=990008), "MAGE", "affliction", 20, "Horde", prof, set()))
            self.assertFalse(score.eligible(dict(item, id=990009), "MAGE", "affliction", 20, "Horde", prof, set()))
            self.assertTrue(score.eligible(dict(item, id=990009), "MAGE", "affliction", 20, "Alliance", prof, set()))
            elwynn = dict(item, id=990010)
            score.QUEST_FACTION[990010] = "Alliance"
            self.assertFalse(score.eligible(elwynn, "MAGE", "affliction", 20, "Horde", prof, set()))
            self.assertTrue(score.eligible(elwynn, "MAGE", "affliction", 20, "Alliance", prof, set()))
        finally:
            for key, prev in saved_src.items():
                if prev is None:
                    score.srcs.pop(key, None)
                else:
                    score.srcs[key] = prev
            if saved_quest.get(990003) is None:
                score.QUEST_FACTION.pop(990003, None)
            else:
                score.QUEST_FACTION[990003] = saved_quest[990003]
            score.QUEST_FACTION.pop(990010, None)

    def test_display_locks_match_the_exclusive_json(self):
        root = Path(__file__).resolve().parents[2]
        pairs = (
            ("vendor_side.json", "Data.VendorSide.generated.lua"),
            ("drop_faction.json", "Data.DropFaction.generated.lua"),
        )
        for json_name, lua_name in pairs:
            sides = json.loads((root / "pipeline" / "data" / json_name).read_text(encoding="utf-8"))
            text = (root / "GearQuest" / "_generated" / lua_name).read_text(encoding="utf-8")
            self.assertGreater(len(sides), 0)
            for iid, side in sides.items():
                self.assertIn(f'[{int(iid)}] = "{side}"', text)

    def test_barrens_is_not_a_horde_quest_map(self):
        text = Path(__file__).resolve().parents[2].joinpath("pipeline/scripts/index_coordinates.py").read_text(encoding="utf-8")
        start = text.index("HORDE_MAPS = {")
        block = text[start:text.index("}", start)]
        self.assertNotIn('"The Barrens"', block)
        self.assertIn("6898", text)


class EquipPercent(unittest.TestCase):
    def test_a_percent_line_is_that_percent(self):
        item = {
            "stats": {"armor": 92, "int": 13, "heal": 27, "damageDone": 27},
            "effects": ["Equip: Improves your chance to hit by 2.0%."],
        }
        out = score._level60_stats(item, 60)
        self.assertEqual(out["hit"], 2)

    def test_old_rating_scale_is_replaced_by_the_line(self):
        one = score._level60_stats(
            {"stats": {"crit": 14}, "effects": ["Equip: Improves your chance to get a critical strike by 1.0%."]},
            22,
        )
        self.assertEqual(one["crit"], 1)
        two = score._level60_stats(
            {
                "stats": {"crit": 28},
                "effects": ["Equip: Improves your chance to get a Critical Strike with Melee and Ranged attacks by 1.0%."],
            },
            60,
        )
        self.assertEqual(two["crit"], 1)

    def test_spell_crit_percent_replaces_the_folded_rating(self):
        out = score._level60_stats(
            {
                "stats": {"spellCrit": 28},
                "effects": ["Equip: Improves your chance to get a Critical Strike with Spells by 1.0%."],
            },
            60,
        )
        self.assertEqual(out["crit"], 1)

    def test_haste_percent_and_a_rating_number_becomes_the_percent(self):
        haste = score._level60_stats(
            {"stats": {}, "effects": ["Equip: Increases your attack speed and casting speed by 2%."]},
            40,
        )
        self.assertEqual(haste["haste"], 2)
        kept = score._level60_stats(
            {"stats": {"hit": 16}, "effects": ["Equip: Improves your chance to hit by 1.0%."]},
            60,
        )
        self.assertEqual(kept["hit"], 1)

    def test_a_spell_specific_crit_is_not_generic_crit(self):
        out = score._level60_stats(
            {"stats": {}, "effects": ["Equip: Increases the critical strike chance of your Flash of Light by 2%."]},
            60,
        )
        self.assertFalse(out.get("crit"))


class TooltipHand(unittest.TestCase):
    def test_tooltip_main_hand_beats_a_stored_one_hand(self):
        # Bloodrazor is stored One-Hand. Forever says Main Hand.
        # The tooltip cache is not in the repo, so CI reads no TIP_HAND rows.
        from unittest import mock
        it = {"id": 809, "cls": 2, "slot": "OneHand", "inv": 13, "kind": "Sword1H"}
        with mock.patch.dict(score.TIP_HAND, {809: "Main Hand"}):
            self.assertTrue(score.is_mainhand_only(it))
            self.assertFalse(score.is_either_hand(it))
            for cls, spec in (("ROGUE", "combat"), ("WARRIOR", "fury"), ("HUNTER", "survival"), ("WARRIOR", "arms")):
                self.assertTrue(score.slot_rejects_item(it, "SecondaryHand", cls, spec, 50, 20, False))

    def test_a_shield_is_not_an_off_hand_weapon(self):
        # A shield tooltip says Off Hand. As a weapon it filled the 30-weapon
        # cap and left Protection warrior one main-hand weapon at 41-59.
        from unittest import mock
        shield = {"id": 1979, "cls": 4, "slot": "OffHand", "inv": 14, "kind": "Shield"}
        with mock.patch.dict(score.TIP_HAND, {1979: "Off Hand"}):
            self.assertFalse(score.is_offhand_only(shield))
            self.assertIsNone(score.weapon_hand(shield, "SecondaryHand"))
            self.assertFalse(score.pick_is_ranked_weapon("SecondaryHand", {"hand": score.weapon_hand(shield, "SecondaryHand")}))
            self.assertTrue(score.slot_rejects_item(shield, "SecondaryHand", "WARRIOR", "fury", 30, 20, False)
                            or not (score.is_either_hand(shield) or score.is_offhand_only(shield)))


class FeralRelics(unittest.TestCase):
    def test_ferocity_scores_the_live_energy_line(self):
        import relic_score
        it = {
            "effects": ["Equip: Reduces the energy cost of Claw and Rake by 2."],
            "flags": ["unscored:Increases the damage of your Claw and Rake abilites by 20."],
        }
        self.assertGreater(relic_score.score_relic(it, "DRUID", "feral", {}, 60), 0.65)
        self.assertTrue(score.relic_ok(it, "DRUID", "feral"))
        self.assertFalse(score.relic_ok(it, "DRUID", "bear"))

    def test_ursine_twins_stay_off_the_cat_list(self):
        it = {
            "effects": [
                "Equip: Your Lacerate hits have a 10% chance to reset the cooldown on Mangle (Bear)."
            ],
        }
        self.assertFalse(score.relic_ok(it, "DRUID", "feral"))
        self.assertTrue(score.relic_ok(it, "DRUID", "bear"))
        import relic_score
        self.assertGreater(relic_score.score_relic(it, "DRUID", "bear", {}, 60), 0.65)

    def test_brutality_scores_for_bear(self):
        import relic_score
        it = {"effects": ["Equip: Reduces the Rage cost of Maul and Swipe by 2."]}
        self.assertGreater(relic_score.score_relic(it, "DRUID", "bear", {}, 60), 0.65)
        self.assertTrue(score.relic_ok(it, "DRUID", "bear"))
        self.assertFalse(score.relic_ok(it, "DRUID", "feral"))


class StoredFacts(unittest.TestCase):
    """v1.5.0 reports. A scrape or an ingest must not bring these back."""

    @classmethod
    def setUpClass(cls):
        root = Path(__file__).resolve().parents[2] / "pipeline" / "data"
        items = json.loads((root / "items.json").read_text(encoding="utf-8-sig"))
        rows = items.values() if isinstance(items, dict) else items
        cls.items = {str(r.get("id")): r for r in rows if isinstance(r, dict)}
        cls.revisions = json.loads((root / "hunt_revisions.json").read_text(encoding="utf-8-sig"))
        cls.overrides = json.loads((root / "client_item_overrides.json").read_text(encoding="utf-8-sig"))

    def stats(self, item_id):
        return self.items[str(item_id)].get("stats") or {}

    def test_set_block_is_not_the_piece(self):
        from ingest_forever_wowhead import parse_tooltip
        tip = ('<table><tr><td>Item Level 58<br><!--stat7-->+7 Stamina<br></td></tr></table>'
               '<a href="/forever/item-set=1234/blessed-plate">Blessed Plate</a>'
               '<span class="q0">(2) Set: +10 All Resistances.</span>'
               '<span class="q0">(6) Set: Increases damage done by Holy spells and effects by up to 29.</span>')
        stats = parse_tooltip(tip)["stats"]
        self.assertEqual(stats.get("sta"), 7)
        self.assertNotIn("spHoly", stats)
        self.assertNotIn("resFire", stats)

    def test_blessed_plate_helm_has_no_set_bonus(self):
        stats = self.stats(250593)
        self.assertNotIn("spHoly", stats)
        self.assertNotIn("resFire", stats)

    def test_quelserrar_is_scored_from_the_sheet_only(self):
        item = self.items["18348"]
        self.assertEqual(item.get("ilvl"), 70)
        self.assertEqual(item.get("dps"), 51.5)
        self.assertEqual((item.get("stats") or {}).get("sta"), 13)
        scored = score._level60_stats(item, 60)
        for key in ("defense", "armor", "ap", "apVs"):
            self.assertEqual(scored.get(key) or 0, (item.get("stats") or {}).get(key) or 0, key)
        listed = score.EFFECT_SCORES["18348"]["values"]
        row = score.W60["WARRIOR"]["protection"]
        points = score.effect_points(
            item, "WARRIOR", "protection", row["weights"], row.get("dpsWeight", 0), 60)
        self.assertGreater(points, 0)
        self.assertEqual(points, listed["WARRIOR"]["protection"][1])

    def test_an_accepted_effect_never_asks_procs(self):
        item = {"id": 1, "procs": ["Chance on hit: Blasts the target for 100 Fire damage."], "effects": []}
        kept = score.EFFECT_SCORES
        try:
            score.EFFECT_SCORES = {}
            self.assertEqual(score.effect_points(item, "WARRIOR", "arms", {}, 14, 60), 0.0)
            score.EFFECT_SCORES = {"1": {"values": {"WARRIOR": {"arms": [2.5, 9.0]}}}}
            self.assertEqual(score.effect_points(item, "WARRIOR", "arms", {}, 14, 59), 2.5)
            self.assertEqual(score.effect_points(item, "WARRIOR", "arms", {}, 14, 60), 9.0)
            # Accepted with no number for this spec is 0.
            self.assertEqual(score.effect_points(item, "WARRIOR", "fury", {}, 14, 60), 0.0)
        finally:
            score.EFFECT_SCORES = kept

    def test_the_sheet_pull_reads_only_accepted_rows(self):
        from build_effect_review import SPEC_LABEL
        from pull_effect_scores import accepted_items
        head = ["Id", "Name", "Effect", "Accepted"]
        for label in SPEC_LABEL.values():
            head += [f"{label} 1-59", f"{label} 60"]
        at = head.index("Warrior Arms 60")
        def line(item_id, mark, value):
            row = [item_id, "x", "Use: y.", mark] + ["No value: z."] * (len(head) - 4)
            row[at] = value
            return row
        blank = [""] * len(head)
        box = ["Your name", "Item"] + [""] * (len(head) - 2)
        rows = [blank] * 4 + [head, line(1, "Yes", 4.256), line(2, "No", 9), blank, box]
        self.assertEqual(
            accepted_items(rows, {"1": "One", "2": "Two"}),
            {"1": {"name": "One", "effect": "Use: y.", "values": {"WARRIOR": {"arms": [0.0, 4.26]}}}},
        )
        for bad in (line(1, "Yes", "4,25"), line(1, "maybe", 4), line(3, "Yes", 4)):
            with self.assertRaises(SystemExit):
                accepted_items([blank] * 4 + [head, bad], {"1": "One"})

    def test_protectors_chain_leggings_are_tank_gear(self):
        item = self.items["250495"]
        self.assertFalse(score.item_is_spell_gear(item))
        self.assertEqual((item.get("stats") or {}).get("defense"), 5)
        self.assertEqual((item.get("stats") or {}).get("damageDone"), 6)

    def test_spell_stat_cloak_still_ranks_for_a_physical_spec(self):
        item = self.items["278917"]
        self.assertTrue(score.item_is_spell_gear(item))
        self.assertFalse(
            score.slot_rejects_item(item, "Back", "WARRIOR", "protection", 60, None, True)
        )
        self.assertFalse(
            score.slot_rejects_item(item, "Back", "HUNTER", "beast_mastery", 60, 20, True)
        )

    def test_timed_parry_proc_is_not_stored(self):
        from ingest_forever_wowhead import parse_tooltip
        tip = ('<table><tr><td>Item Level 46<br><span class="q2">Equip: Increases your chance '
               'to parry an attack by 2% for 9 sec.</span></td></tr></table>')
        self.assertNotIn("parry", parse_tooltip(tip)["stats"])
        self.assertNotIn("parry", self.stats(9379))

    def test_one_resistance_key_is_gone(self):
        holders = [i for i, r in self.items.items() if "resist" in (r.get("stats") or {})]
        self.assertEqual(holders, [], "store resFire, resNature, resFrost, resShadow, resArcane")

    def test_moonmist_mask_keeps_the_client_stats(self):
        pin = self.overrides["278929"]["stats"]
        self.assertEqual((pin["int"], pin["spi"], pin["heal"], pin["damageDone"]), (19, 27, 29, 10))

    def test_every_revision_names_who_and_when(self):
        rows = {k: v for k, v in self.revisions.items() if k.isdigit()}
        missing = [k for k, v in rows.items() if not v.get("reportedBy") or not v.get("date")]
        self.assertEqual(missing, [])

    def test_forever_suffix_rows_survive_a_rebuild(self):
        root = Path(__file__).resolve().parents[2] / "pipeline" / "data"
        rows = json.loads((root / "items_random.json").read_text(encoding="utf-8-sig"))
        suffixes = {k: {r["suffix"] for r in v} for k, v in rows.items()}
        expected = {
            "8196": "of Magic",
            "15234": "of the Sorcerer",
            "1207": "of the Sorcerer",
            "10062": "of Shadow Wrath",
            "9938": "of Shadow Wrath",
            "1640": "of Agility",
        }
        for item_id, suffix in expected.items():
            self.assertIn(suffix, suffixes.get(item_id, set()),
                          f"{item_id} lost {suffix}: use convert-classic-random-to-pipeline.mjs --fill-missing")
        self.assertEqual(len(rows["1640"]), 17)

    def test_idol_of_the_dream_keeps_both_honored_standings(self):
        reps = self.items["220606"].get("reqRep") or []
        self.assertEqual(
            reps,
            [
                ["Azeroth Commerce Authority", "Honored"],
                ["Durotar Supply and Logistics", "Honored"],
            ],
        )
        locked = ((self.revisions.get("items") or {}).get("220606") or {}).get("lock") or {}
        self.assertEqual(locked.get("reqRep"), reps)
        idol = {"id": 220606, "reqRep": reps}
        self.assertTrue(score.rep_ok(idol, "Alliance"))
        self.assertTrue(score.rep_ok(idol, "Horde"))

    def test_watchers_rings_are_both_factions(self):
        self.assertNotIn("The Watchers", score.REP_FACTION)
        ring = self.items["275968"]
        self.assertEqual(ring.get("reqRep"), [["The Watchers", "Friendly"]])
        both = {"id": 275968, "reqRep": ring.get("reqRep")}
        self.assertTrue(score.rep_ok(both, "Alliance"))
        self.assertTrue(score.rep_ok(both, "Horde"))
        horde = {"id": 272059, "reqRep": [["Darkspear Raiders", "Friendly"]]}
        self.assertFalse(score.rep_ok(horde, "Alliance"))
        self.assertTrue(score.rep_ok(horde, "Horde"))
        for name in ("Honor Hold", "Kurenai", "Thrallmar", "The Mag'har", "Tranquillien"):
            self.assertNotIn(name, score.REP_FACTION)
        self.assertNotIn("Kirin Tor", score.REP_FACTION)
        self.assertEqual(score.VENDOR_SIDE.get(277048), "Alliance")
        self.assertEqual(score.VENDOR_SIDE.get(277055), "Alliance")
        self.assertEqual(score.NPC_FACTION.get("Archmage Alvareaux"), "Alliance")


class ResistanceSchools(unittest.TestCase):
    def test_each_school_and_all_resistances(self):
        from ingest_forever_wowhead import parse_tooltip
        tip = ("<table><tr><td>Item Level 40<br>+10 Fire Resistance<br>+10 Frost Resistance"
               "<br>+3 All Resistances<br></td></tr></table>")
        stats = parse_tooltip(tip)["stats"]
        self.assertEqual(stats["resFire"], 13)
        self.assertEqual(stats["resFrost"], 13)
        self.assertEqual(stats["resShadow"], 3)
        self.assertNotIn("resist", stats)

    def test_negative_subclass_and_cloak_slot_are_wearable(self):
        from ingest_forever_wowhead import fill_equip_identity, parse_tooltip
        ring = ('<table><tr><td>Finger</td><th><!--scstart4:-2--><span class="q1"></span>'
                '<!--scend--></th></tr></table>')
        parsed = parse_tooltip(ring)
        self.assertEqual(parsed.get("tipClass"), 4)
        self.assertEqual(parsed.get("tipSub"), -2)
        item = {"slot": "Finger", "cls": None, "sub": None, "kind": "?", "inv": 0}
        fill_equip_identity(item, ring)
        self.assertEqual(item["kind"], "Misc")
        self.assertEqual(item["inv"], 11)
        cloak = "<table><tr><td>Back</td></tr></table>"
        cloak_item = {"slot": "Back", "cls": None, "sub": None, "kind": "?", "inv": 0}
        fill_equip_identity(cloak_item, cloak)
        self.assertEqual(cloak_item["kind"], "Misc")
        self.assertEqual(cloak_item["inv"], 16)
        sword = '<table><tr><td>One-Hand</td><th><!--scstart2:7--><span class="q1">Sword</span><!--scend--></th></tr></table>'
        weapon = {"slot": "OneHand", "cls": 2, "sub": 7, "kind": "Sword1H", "inv": 0}
        fill_equip_identity(weapon, sword)
        self.assertEqual(weapon["inv"], 13)

    def test_forever_spell_penetration_wording(self):
        from ingest_forever_wowhead import parse_tooltip
        tip = ('<table><tr><td>Item Level 45<br><span class="q2">Equip: Your spells pierce 3 '
               'Magical Resistances. Gain an additional 7 Spell Piercing in Forest and '
               'Grassland areas.</span></td></tr></table>')
        self.assertEqual(parse_tooltip(tip)["stats"].get("spellPen"), 3)

    def test_all_resistances_wordings(self):
        from ingest_forever_wowhead import parse_tooltip
        staff = "<table><tr><td>Item Level 40<br>+6 to All Resistances<br></td></tr></table>"
        self.assertEqual(parse_tooltip(staff)["stats"]["resArcane"], 6)
        rune = ('<table><tr><td>Item Level 45<br>+10 Fire Resistance<br><span class="q2">Equip: '
                'Increases all Resistances by 3. Gain an additional 7 to all Resistances in '
                'Forest and Grassland areas.</span></td></tr></table>')
        stats = parse_tooltip(rune)["stats"]
        self.assertEqual(stats["resFire"], 13)
        self.assertEqual(stats["resShadow"], 3)

    def test_rotmender_two_piece_is_shadow_resistance(self):
        self.assertEqual(score.rotmender_bonus({"resShadow": 0.1}, 2), 0.5)


class ForeverStatLines(unittest.TestCase):
    def parse(self, equip):
        from ingest_forever_wowhead import parse_tooltip
        return parse_tooltip('<table><tr><td>Item Level 50<br><span class="q2">Equip: '
                             + equip + '</span></td></tr></table>')

    def test_spell_damage_and_healing_is_both(self):
        stats = self.parse("Increases spell damage and healing by up to 18.")["stats"]
        self.assertEqual((stats.get("heal"), stats.get("damageDone")), (18, 18))

    def test_capital_mana_per_5_keeps_the_always_on_sentence(self):
        stats = self.parse("Restores 5 Mana per 5 sec. Restores an additional 10 Mana per 5 sec "
                           "in Forest and Grassland areas.")["stats"]
        self.assertEqual(stats.get("mp5"), 5)

    def test_area_only_regen_is_not_scored(self):
        out = self.parse("Restores 30 Health per 5 sec in Swamp areas.")
        self.assertNotIn("hp5", out["stats"])
        self.assertTrue(any(f.startswith("unscored:") for f in out["flags"]))

    def test_attack_power_against_a_creature_type(self):
        stats = self.parse("+<!--rtg131-->9 Attack Power against Beasts.")["stats"]
        self.assertEqual(stats.get("apVs"), 9)
        self.assertNotIn("ap", stats)

    def test_standing_still_doubles_an_always_on_heal_line(self):
        # Legwraps of Gathering Flame. The "for 5 sec" is the doubling
        # condition, not a proc. Only the always-on amount is stored.
        stats = self.parse("Increases healing done by up to 44 and damage done by up to 15 for all "
                           "magical spells and effects. When you have not moved for 5 sec, this "
                           "effect is doubled.")["stats"]
        self.assertEqual((stats.get("heal"), stats.get("damageDone")), (44, 15))
        self.assertNotIn("sp_from_heal", stats)

    def test_the_damage_half_counts_for_a_damage_caster(self):
        # Stored as sp_from_heal, the damage half made these healing-only and
        # took them off every mage, warlock, and shadow priest list.
        items = json.loads((Path(__file__).resolve().parents[2] / "pipeline" / "data" / "items.json")
                           .read_text(encoding="utf-8-sig"))
        for item_id, heal, damage in (("278970", 44, 15), ("278203", 22, 7),
                                      ("278545", 18, 6), ("279863", 11, 4)):
            stats = items[item_id]["stats"]
            self.assertEqual((stats.get("heal"), stats.get("damageDone")), (heal, damage), msg=item_id)
            self.assertFalse(score.item_is_heal_only(items[item_id]), msg=item_id)

    def test_damage_and_healing_for_all_magical_spells(self):
        # Snowrunners. The Snowy-areas sentence only doubles the amount.
        stats = self.parse("Increases damage and healing done by up to 21 for all magical spells and "
                           "effects. This effect is doubled in Snowy areas.")["stats"]
        self.assertEqual((stats.get("heal"), stats.get("damageDone")), (21, 21))

    def test_a_timed_effect_is_still_a_proc(self):
        stats = self.parse("Increases healing done by up to 44 and damage done by up to 15 for all "
                           "magical spells and effects for 10 sec.")["stats"]
        self.assertNotIn("heal", stats)
        self.assertNotIn("damageDone", stats)


class EngineeringWearLevel(unittest.TestCase):
    """An Engineering piece with no Requires Level starts at the level its skill can be reached."""

    def wear(self, item_id, skill, rlvl=0):
        before = score.ENGINEERING_WEAR.get(item_id)
        score.ENGINEERING_WEAR[item_id] = skill
        try:
            return score.eff_req({"id": item_id, "rlvl": rlvl, "ilvl": 30})
        finally:
            if before is None:
                score.ENGINEERING_WEAR.pop(item_id, None)
            else:
                score.ENGINEERING_WEAR[item_id] = before

    def test_rank_levels(self):
        for skill, level in ((75, 1), (100, 10), (150, 10), (151, 20), (225, 20), (226, 35), (300, 35)):
            self.assertEqual(self.wear(999901, skill), level, msg=f"Engineering {skill}")

    def test_a_stated_level_wins(self):
        self.assertEqual(self.wear(999901, 150, rlvl=25), 25)

    def test_both_gates_keep_the_later_level(self):
        self.assertEqual(self.wear(999901, 225, rlvl=15), 20)
        self.assertEqual(self.wear(999901, 200, rlvl=30), 30)

    def test_specialization_pieces_start_at_30(self):
        self.assertEqual(self.wear(10545, 210), 30)

    def test_a_band_starts_where_an_unstated_piece_can_be_worn(self):
        # Gnomish Harm Prevention Belt is worn from 20 and is a source
        # alternate. An 18-22 band listed it at 18.
        belt = {"id": 999901, "rlvl": 0, "ilvl": 43, "slot": "Waist", "kind": "Leather"}
        top = {"id": 999902, "rlvl": 16, "ilvl": 24, "slot": "Waist", "kind": "Leather"}
        per = {("Horde", lv, "Waist"): [(9.0, top, None)] for lv in range(18, 23)}
        alts = {("Horde", lv, "Waist"): [(1.0, belt, None)] for lv in range(20, 23)}
        score.ENGINEERING_WEAR[999901] = 215
        try:
            bands = score.collapse(per, ("Horde",), ["Waist"], range(18, 23), alts)
        finally:
            score.ENGINEERING_WEAR.pop(999901, None)
        self.assertEqual([(b[2], b[3]) for b in bands], [(18, 19), (20, 22)])

    def test_a_skill_without_the_tooltip_line_keeps_the_old_rule(self):
        # Gnomish Mind Control Cap has reqSkills and no Requires Engineering line.
        self.assertNotIn(10726, score.ENGINEERING_WEAR)
        items = json.loads((Path(__file__).resolve().parents[2] / "pipeline" / "data" / "items.json")
                           .read_text(encoding="utf-8-sig"))
        cap = items["10726"] if isinstance(items, dict) else next(r for r in items if r["id"] == 10726)
        self.assertEqual(cap.get("rlvl") or 0, 0)
        self.assertEqual(score.eff_req(cap), max(1, score.srcs["10726"].get("gateLevel") or 0,
                                                 score.ILVL_FLOOR.get(str(cap["ilvl"]), 0)))

    def test_stored_tooltips_when_the_local_cache_is_there(self):
        tips = Path(__file__).resolve().parents[2] / "pipeline" / "data" / "forever_wowhead" / "hunt_tooltips.json"
        if not tips.exists():
            self.skipTest("hunt_tooltips.json is a local cache")
        self.assertEqual(score.ENGINEERING_WEAR.get(4385), 150)
        self.assertEqual(score.ENGINEERING_WEAR.get(4373), 120)
        self.assertNotIn(10726, score.ENGINEERING_WEAR)


class PvpSealUpgrades(unittest.TestCase):
    """The epic is the blue piece of the same material, slot, and faction, plus the seal."""

    def setUp(self):
        import apply_pvp_seal_upgrades as seal
        self.seal = seal
        self.vendors = {
            "Alliance": {"npc": "Captain Dirgehammer", "zone": "Stormwind City"},
            "Horde": {"npc": "Lady Palanseer", "zone": "Orgrimmar"},
        }

    def test_knight_champion_is_not_the_horde_champion(self):
        self.assertEqual(self.seal.epic_title("Premier Knight-Champion's Chain Boots"), ("Alliance", "Knight-Champion's"))
        self.assertEqual(self.seal.epic_title("Premier Champion's Magus Handguards"), ("Horde", "Champion's"))

    def test_pairs_on_material_slot_and_faction(self):
        items = {
            "1": {"name": "Premier Chain Headguard", "quality": 3, "cls": 4, "slot": "Head"},
            "2": {"name": "Premier Chain Headguard", "quality": 3, "cls": 4, "slot": "Head"},
            "3": {"name": "Premier Warlord's Chain Helmet", "quality": 4, "cls": 4, "slot": "Head"},
            "4": {"name": "Premier Field Marshal's Chain Helm", "quality": 4, "cls": 4, "slot": "Head"},
            "5": {"name": "Premier High Warlord's Shield Wall", "quality": 4, "cls": 4, "slot": "Shield"},
        }
        sources = {"1": {"npc": "Lady Palanseer"}, "2": {"npc": "Captain Dirgehammer"}}
        pairs, problems = self.seal.pair_all(items, sources, {"Head"}, self.vendors)
        self.assertEqual(pairs["3"]["blue"], 1)
        self.assertEqual(pairs["4"]["blue"], 2)
        self.assertNotIn("5", pairs)
        self.assertEqual(problems, [])


if __name__ == "__main__":
    unittest.main()
