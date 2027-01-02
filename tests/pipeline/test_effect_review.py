"""Confirmed tooltip readings in build_effect_review.py.

Run: python -m unittest discover -s tests/pipeline -v
"""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "pipeline" / "scripts"))
import build_effect_review as review  # noqa: E402

ITEMS = json.loads((ROOT / "pipeline" / "data" / "items.json").read_text(encoding="utf-8"))
W59 = json.loads((ROOT / "pipeline" / "data" / "weights.json").read_text(encoding="utf-8"))
W60 = json.loads((ROOT / "pipeline" / "data" / "weights_60.json").read_text(encoding="utf-8"))


def score(iid, line, cls, spec, band=59):
    review.load_forever_wear()
    review.load_measured_ppm()
    item = dict(ITEMS[str(iid)])
    item["id"] = iid
    row = (W60 if band == 60 else W59)[cls][spec]
    return review.estimate_line(line, item, row, band, spec, cls)


class EffectReadings(unittest.TestCase):
    def test_wielder_heal_is_not_damage(self):
        pts, _why = score(6660, ITEMS["6660"]["procs"][0], "ROGUE", "combat")
        self.assertAlmostEqual(pts, 0.13, places=2)
        pts60, _why = score(6660, ITEMS["6660"]["procs"][0], "ROGUE", "combat", 60)
        self.assertAlmostEqual(pts60, 0.13, places=2)

    def test_self_damage_is_not_a_gain(self):
        line = (
            "Use: Increase your run speed by 60% for 10 sec, but deals 100 to 500 "
            "damage and drains 100 to 500 mana every 2 seconds. (5 Min Cooldown)"
        )
        pts, _why = score(4984, line, "ROGUE", "combat")
        self.assertEqual(pts, 0.0)

    def test_target_attack_power_is_not_the_wearers(self):
        line = "Chance on hit: Reduces target enemy's attack power by 84 for 30 sec."
        pts, _why = score(1727, line, "WARRIOR", "arms")
        self.assertEqual(pts, 0.0)

    def test_damage_over_time_counts_every_tick(self):
        line = (
            "Chance on hit: Deals 51 Nature damage every 2 sec to all enemies "
            "within an 8 yard radius of the caster for 10 sec."
        )
        pts, _why = score(12969, line, "WARRIOR", "arms")
        self.assertAlmostEqual(pts, 52.71, places=2)
        pts60, _why = score(12969, line, "WARRIOR", "arms", 60)
        self.assertAlmostEqual(pts60, 52.71, places=2)
        enh, _why = score(12969, line, "SHAMAN", "enhancement", 60)
        self.assertAlmostEqual(enh, 57.98, places=2)

    def test_longest_duration_wins(self):
        line = (
            "Chance on hit: Knocks target silly for 2 sec and increases Strength "
            "by 53 for 20 sec."
        )
        pts, _why = score(13393, line, "WARRIOR", "arms")
        self.assertAlmostEqual(pts, 25.79, places=1)

    def test_mindtap_subtracts_intellect_and_counts_mana(self):
        line = (
            "Use: Tap your mind, restoring 1250 mana over 10 sec, but reducing "
            "Intellect by 60 for 2 min. (7 Min Cooldown)"
        )
        pts, _why = score(18371, line, "PALADIN", "holy")
        self.assertAlmostEqual(pts, 1.80, places=2)
        pts60, _why = score(18371, line, "PALADIN", "holy", 60)
        self.assertAlmostEqual(pts60, 1.94, places=2)

    def test_health_ticks_count_the_full_use(self):
        line = "Use: Restores 100 health every 1 sec for 10 sec. (20 Min Cooldown)"
        pts, _why = score(16768, line, "PALADIN", "protection")
        self.assertAlmostEqual(pts, 0.42, places=2)

    def test_struck_damage_uses_hits_taken(self):
        line = "Equip: When struck in combat you inflict 3 Nature and 3 Arcane damage to the attacker."
        pts, _why = score(278506, line, "DRUID", "bear", 60)
        self.assertAlmostEqual(pts, 14.70, places=2)

    def test_internal_cooldown_waits_for_the_next_proc(self):
        line = (
            "Equip: Has a 15% chance when landing a harmful spell or attack to "
            "Smite the target for 101 to 123 Holy damage. (Proc chance: 15%, 20s cooldown)"
        )
        review.load_forever_wear()
        review.load_measured_ppm()
        item = dict(ITEMS["867"])
        item["id"] = 1
        row = W59["WARRIOR"]["arms"]
        pts, _why = review.estimate_line(line, item, row, 59, "arms", "WARRIOR")
        self.assertAlmostEqual(pts, 21.38, places=2)

    def test_gloves_of_holy_might_proc_at_most_once_a_minute(self):
        line = (
            "Equip: Has a 15% chance when landing a harmful spell or attack to "
            "Smite the target for 101 to 123 Holy damage. Damage is tripled against Undead. "
            "(Proc chance: 15%, 20s cooldown)"
        )
        arms, _why = score(867, line, "WARRIOR", "arms")
        rogue, _why = score(867, line, "ROGUE", "combat")
        hunter, _why = score(867, line, "HUNTER", "marksmanship")
        self.assertAlmostEqual(arms, 13.07, places=2)
        self.assertAlmostEqual(rogue, 28.00, places=2)
        self.assertAlmostEqual(hunter, 26.13, places=2)
        arms60, _why = score(867, line, "WARRIOR", "arms", 60)
        rogue60, _why = score(867, line, "ROGUE", "combat", 60)
        hunter60, _why = score(867, line, "HUNTER", "marksmanship", 60)
        feral60, _why = score(867, line, "DRUID", "feral", 60)
        self.assertAlmostEqual(arms60, 10.00, places=2)
        self.assertAlmostEqual(rogue60, 10.00, places=2)
        self.assertAlmostEqual(hunter60, 10.00, places=2)
        self.assertAlmostEqual(feral60, 9.15, places=2)

    def test_named_effect_caps(self):
        whelp = (
            "Equip: 5% chance of dealing 30 to 50 Fire damage on a successful "
            "melee attack. (Proc chance: 10%)"
        )
        rogue, _why = score(7284, whelp, "ROGUE", "combat")
        survival, _why = score(7284, whelp, "HUNTER", "survival")
        enhance, _why = score(7284, whelp, "SHAMAN", "enhancement")
        ret, _why = score(7284, whelp, "PALADIN", "retribution")
        self.assertAlmostEqual(rogue, 10.00, places=2)
        self.assertAlmostEqual(survival, 10.00, places=2)
        self.assertAlmostEqual(enhance, 10.00, places=2)
        self.assertAlmostEqual(ret, 6.63, places=2)

        ring = (
            "Use: A protective mana shield surrounds the caster absorbing 500 "
            "damage. While the shield holds, increases mana regeneration by 22 "
            "every 5 sec for 30 min. (30 Min Cooldown)"
        )
        warrior, why = score(13143, ring, "WARRIOR", "protection", 60)
        paladin, _why = score(13143, ring, "PALADIN", "protection", 60)
        shaman, _why = score(13143, ring, "SHAMAN", "enhancement_tank", 60)
        bear, _why = score(13143, ring, "DRUID", "bear", 60)
        self.assertEqual(warrior, 0.0)
        self.assertIn("Protection warrior", why)
        self.assertAlmostEqual(paladin, 10.00, places=2)
        self.assertAlmostEqual(shaman, 10.00, places=2)
        self.assertAlmostEqual(bear, 10.00, places=2)

        wand = "Equip: Chance on hit to restore 65 mana. (10ms cooldown)"
        holy, _why = score(18483, wand, "PRIEST", "holy", 60)
        disc, _why = score(18483, wand, "PRIEST", "discipline", 60)
        shadow, _why = score(18483, wand, "PRIEST", "shadow", 60)
        self.assertAlmostEqual(holy, 30.00, places=2)
        self.assertAlmostEqual(disc, 30.00, places=2)
        self.assertAlmostEqual(shadow, 6.74, places=2)

        helm = (
            "Use: Hurls a fiery ball that causes 286 to 376 Fire damage and an "
            "additional 132 damage over 8 sec. (5 Min Cooldown)"
        )
        combat, _why = score(8348, helm, "ROGUE", "combat", 60)
        arms, _why = score(8348, helm, "WARRIOR", "arms")
        self.assertAlmostEqual(combat, 10.00, places=2)
        self.assertAlmostEqual(arms, 10.00, places=2)

        mind = (
            "Use: Tap your mind, restoring 1250 mana over 10 sec, but reducing "
            "Intellect by 60 for 2 min. (7 Min Cooldown)"
        )
        priest, _why = score(18371, mind, "PRIEST", "holy", 60)
        resto, _why = score(18371, mind, "DRUID", "restoration")
        holy_pal, _why = score(18371, mind, "PALADIN", "holy", 60)
        self.assertAlmostEqual(priest, 10.00, places=2)
        self.assertAlmostEqual(resto, 10.00, places=2)
        self.assertAlmostEqual(holy_pal, 1.94, places=2)

    def test_highborne_research_tablet_scores_at_most_10(self):
        line = (
            "Equip: Chance on hit to deal 69 to 81 Arcane damage. "
            "Deals 2 times as much damage to Naga and Satyrs."
        )
        for band in (59, 60):
            for cls, spec in (("ROGUE", "combat"), ("HUNTER", "beast_mastery"), ("DRUID", "bear"), ("WARRIOR", "fury")):
                pts, _why = score(260205, line, cls, spec, band)
                self.assertAlmostEqual(pts, 10.0, places=2)
            tank, _why = score(260205, line, "WARRIOR", "protection", band)
            self.assertAlmostEqual(tank, 4.38, places=2)

    def test_heart_of_wyrmthalak_is_four_procs_and_not_for_casters(self):
        line = (
            "Equip: Melee and Ranged attacks have a chance to deal 112 to 168 "
            "Fire damage. Deals 3 times as much damage to Orcs."
        )
        ret, _why = score(22321, line, "PALADIN", "retribution", 60)
        hunter, _why = score(22321, line, "HUNTER", "beast_mastery", 60)
        feral, _why = score(22321, line, "DRUID", "feral", 60)
        tank, _why = score(22321, line, "WARRIOR", "protection", 60)
        bear, _why = score(22321, line, "DRUID", "bear", 60)
        battle, _why = score(22321, line, "MAGE", "battlemage_frost", 60)
        shock, _why = score(22321, line, "PALADIN", "shockadin", 60)
        self.assertAlmostEqual(ret, 70.0, places=2)
        self.assertAlmostEqual(hunter, 70.0, places=2)
        self.assertAlmostEqual(feral, 70.0, places=2)
        self.assertAlmostEqual(tank, 16.33, places=2)
        self.assertAlmostEqual(bear, 45.73, places=2)
        self.assertAlmostEqual(battle, 9.33, places=2)
        self.assertAlmostEqual(shock, 9.33, places=2)
        prot_pal, _why = score(22321, line, "PALADIN", "protection", 60)
        self.assertAlmostEqual(prot_pal, 9.33, places=2)

    def test_ironfoe_tank_effect_uses_the_melee_spec_price(self):
        line = (
            "Equip: Attacks have a chance to grant 2 extra attacks on your next swing. "
            "Attacks against Orcs are 2 times as likely to activate this effect. "
            "(Proc chance: 6%, 100ms cooldown)"
        )
        prot, _why = score(11684, line, "WARRIOR", "protection", 60)
        prot59, _why = score(11684, line, "WARRIOR", "protection", 55)
        tank, _why = score(11684, line, "SHAMAN", "enhancement_tank", 60)
        arms, _why = score(11684, line, "WARRIOR", "arms", 60)
        enh, _why = score(11684, line, "SHAMAN", "enhancement", 60)
        pal, _why = score(11684, line, "PALADIN", "protection", 60)
        bear, _why = score(11684, line, "DRUID", "bear", 60)
        self.assertAlmostEqual(prot, 40.0, places=2)
        self.assertAlmostEqual(prot59, 40.0, places=2)
        self.assertAlmostEqual(tank, 20.12, places=2)
        self.assertAlmostEqual(arms, 18.29, places=2)
        self.assertAlmostEqual(enh, 20.12, places=2)
        self.assertAlmostEqual(pal, 1.31, places=2)
        self.assertAlmostEqual(bear, 12.8, places=2)

    def test_heart_holy_and_casters_score_nothing(self):
        line = (
            "Equip: Melee and Ranged attacks have a chance to deal 112 to 168 "
            "Fire damage. Deals 3 times as much damage to Orcs."
        )
        holy, _why = score(22321, line, "PALADIN", "holy", 60)
        self.assertEqual(holy, 0.0)
        for cls, spec in (
            ("MAGE", "frost"),
            ("PRIEST", "shadow"),
            ("WARLOCK", "destruction"),
            ("DRUID", "balance"),
            ("SHAMAN", "elemental"),
        ):
            pts, why = score(22321, line, cls, spec, 60)
            self.assertEqual(pts, 0.0, spec)
            self.assertIn("states no spell", why)

    def test_caster_still_scores_a_line_that_states_a_spell(self):
        line = (
            "Equip: Has a 15% chance when landing a harmful spell or attack "
            "to deal 100 Fire damage."
        )
        pts, _why = score(22321, line, "MAGE", "frost", 60)
        self.assertGreater(pts, 0.0)
        wand, _why = score(18483, ITEMS["18483"]["procs"][0], "PRIEST", "holy", 60)
        self.assertGreater(wand, 0.0)

    def test_caster_does_not_get_a_melee_extra_attack(self):
        line = "Equip: 1% chance on Melee hit to gain 1 extra attack. (Proc chance: 3%, 2s cooldown)"
        pts, why = score(11815, line, "MAGE", "frost", 60)
        self.assertEqual(pts, 0.0)
        self.assertIn("states no spell", why)

    def test_ally_armor_is_not_the_wearers(self):
        line = "Equip: While in combat, your healing spells have a chance to grant an ally 300 armor for 10 sec."
        pts, _why = score(274430, line, "PALADIN", "protection")
        self.assertEqual(pts, 0.0)

    def test_creature_only_damage_is_zero(self):
        line = "Equip: Harmful spell casts and attacks against Furbolg have a chance to deal 84 to 126 Nature damage."
        pts, why = score(269741, line, "MAGE", "frost")
        self.assertEqual(pts, 0.0)
        self.assertIn("creature type", why)

    def test_demon_only_damage_is_scored(self):
        line = (
            "Equip: Melee and ranged attacks against Demons have a chance to "
            "deal 368 to 416 Shadowflame damage. (100ms cooldown)"
        )
        tank, _why = score(280573, line, "WARRIOR", "protection", 60)
        rogue, _why = score(280573, line, "ROGUE", "combat", 60)
        holy, why = score(280573, line, "PALADIN", "holy", 60)
        self.assertGreater(tank, 0.0)
        self.assertGreater(rogue, tank)
        self.assertLess(rogue, 70.0)
        self.assertEqual(holy, 0.0)
        self.assertIn("states no spell", why)

    def test_rumination_strike_after_a_miss_is_scored(self):
        line = "Equip: Misses with Rumination have a 50% chance to strike again. (Proc chance: 50%, 6s cooldown)"
        combat, _why = score(278218, line, "ROGUE", "combat", 60)
        holy, why = score(278218, line, "PALADIN", "holy", 60)
        self.assertGreater(combat, 10.0)
        self.assertEqual(holy, 0.0)
        self.assertIn("states no spell", why)

    def test_tank_absorb_is_worth_more_than_health_per_5(self):
        line = (
            "Use: Absorbs 450 damage for 15 sec. If this shield expires before "
            "15 sec, 90 to 110 Nature damage will be dealt to all enemies in "
            "melee range. (5 Min Cooldown)"
        )
        tank, _why = score(272437, line, "WARRIOR", "protection", 60)
        fury, _why = score(272437, line, "WARRIOR", "fury", 60)
        self.assertGreater(tank, 2.0)
        self.assertGreater(tank, fury)

    def test_jump_deals_half(self):
        line = (
            "Chance on hit: Hurl spikes at the target, dealing 45 Physical damage "
            "and jumping to 1 additional nearby enemy. Each jump reduces the damage by 50%."
        )
        pts, _why = score(6681, line, "ROGUE", "combat")
        self.assertAlmostEqual(pts, 34.59, places=2)

    def test_bear_does_not_get_spell_hit(self):
        line = "Use: Increases your Spell Hit chance by 7% for 20 sec. (5 Min Cooldown)"
        pts, _why = score(13968, line, "DRUID", "bear")
        self.assertEqual(pts, 0.0)

    def test_frostbolt_mana_is_frost_only(self):
        line = "Equip: Your Frostbolt spells have a 6% chance to restore 50 mana when cast."
        fire, why = score(20035, line, "MAGE", "fire")
        frost, _why = score(20035, line, "MAGE", "frost")
        self.assertEqual(fire, 0.0)
        self.assertIn("Frostbolt", why)
        self.assertGreater(frost, 0.0)

    def test_healer_does_not_life_steal_from_a_melee_proc(self):
        pts, _why = score(10804, "Chance on hit: Steals 75 life from target enemy.", "PRIEST", "holy")
        self.assertEqual(pts, 0.0)

    def test_bolt_half_hits_the_target(self):
        pts, _why = score(280032, ITEMS["280032"]["procs"][0], "HUNTER", "beast_mastery")
        self.assertGreater(pts, 1.0)

    def test_bolts_charged_eyeball_scores_at_most_10(self):
        line = ITEMS["280032"]["procs"][0]
        for band in (59, 60):
            for cls, spec in (("ROGUE", "combat"), ("HUNTER", "beast_mastery"), ("WARRIOR", "arms")):
                pts, _why = score(280032, line, cls, spec, band)
                self.assertAlmostEqual(pts, 10.0, places=2)
            fury, _why = score(280032, line, "WARRIOR", "fury", band)
            self.assertAlmostEqual(fury, 5.2, places=2)

    def test_block_damage_waits_for_a_block_rate(self):
        pts, why = score(7726, "Equip: Deals 13 to 15 Holy damage every time you block.", "PALADIN", "protection")
        self.assertEqual(pts, 0.0)
        self.assertIn("block rate", why)

    def test_cloak_of_flames_scores_every_hit_taken(self):
        line = "Equip: Deals 7 Fire damage to anyone who strikes you with a melee attack."
        pts, _why = score(3475, line, "WARRIOR", "protection", 60)
        self.assertGreater(pts, 1.0)
        holy, _why = score(3475, line, "PALADIN", "holy", 60)
        self.assertEqual(holy, 0.0)

    def test_hunt_wear_levels(self):
        review.load_forever_wear()
        for iid in (7189, 16768, 10645, 10727):
            self.assertEqual(review.wear_required_level(iid, ITEMS[str(iid)], ""), 1)

    def test_raid_cooldown_counts_real_casts(self):
        self.assertEqual(review.raid_casts(120, 60), 4)
        self.assertEqual(review.raid_casts(300, 60), 2)

    def test_hand_of_justice_uses_the_level_60_swing(self):
        line = ITEMS["11815"]["procs"][0]
        ret, _why = score(11815, line, "PALADIN", "retribution", 60)
        combat, _why = score(11815, line, "ROGUE", "combat", 60)
        self.assertAlmostEqual(ret, 7.96, places=2)
        self.assertGreater(combat, ret)
        enh, _why = score(11815, line, "SHAMAN", "enhancement", 60)
        arms, _why = score(11815, line, "WARRIOR", "arms", 60)
        self.assertAlmostEqual(enh, 14.22, places=2)
        self.assertAlmostEqual(arms, 12.93, places=2)
        low = line.lower()
        item = dict(ITEMS["11815"])
        item["id"] = 11815
        self.assertEqual(review.stated_chance(low), 0.01)
        self.assertEqual(review.cooldown_seconds(low), 2.0)
        ret_rate = review.proc_rate(low, 0.01, 2.6, "retribution", item, "PALADIN")
        combat_rate = review.proc_rate(low, 0.01, 2.6, "combat", item, "ROGUE")
        self.assertAlmostEqual(ret_rate, 0.677, places=3)
        self.assertGreater(combat_rate, ret_rate)

    def test_iceblade_frost_uses_each_spec_weapon_weight(self):
        item = dict(ITEMS["13952"])
        item["id"] = 13952
        lines = review.review_effect_lines(13952, item)
        arms = 0.0
        enh = 0.0
        for line in lines:
            arms += score(13952, line, "WARRIOR", "arms", 60)[0]
            enh += score(13952, line, "SHAMAN", "enhancement", 60)[0]
        self.assertAlmostEqual(arms, 168.12, places=2)
        self.assertAlmostEqual(enh, 184.93, places=2)

    def test_beast_mastery_melee_proc_is_zero(self):
        line = ITEMS["4446"]["procs"][0]
        pts, why = score(4446, line, "HUNTER", "beast_mastery")
        self.assertEqual(pts, 0.0)
        self.assertIn("ranged weapon", why)

    def test_unsourced_rows_stay_off(self):
        for iid in (12805, 17733, 17782, 17783, 20525, 286982):
            self.assertIn(iid, review.REVIEW_DROP)
        self.assertNotIn(12469, review.REVIEW_DROP)
        self.assertNotIn(13164, review.REVIEW_DROP)


if __name__ == "__main__":
    unittest.main()
