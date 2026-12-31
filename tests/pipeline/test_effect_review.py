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
        self.assertAlmostEqual(pts, 7.53, places=2)
        pts60, _why = score(12969, line, "WARRIOR", "arms", 60)
        self.assertAlmostEqual(pts60, 7.53, places=2)
        enh, _why = score(12969, line, "SHAMAN", "enhancement", 60)
        self.assertAlmostEqual(enh, pts60, places=2)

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
        self.assertAlmostEqual(pts, 3.0, places=2)

    def test_internal_cooldown_waits_for_the_next_proc(self):
        line = (
            "Equip: Has a 15% chance when landing a harmful spell or attack to "
            "Smite the target for 101 to 123 Holy damage. (Proc chance: 15%, 20s cooldown)"
        )
        pts, _why = score(867, line, "WARRIOR", "arms")
        self.assertAlmostEqual(pts, 3.05, places=2)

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
        self.assertAlmostEqual(tank, 9.33, places=2)
        self.assertAlmostEqual(bear, 9.33, places=2)
        self.assertAlmostEqual(battle, 9.33, places=2)
        self.assertAlmostEqual(shock, 9.33, places=2)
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

    def test_jump_deals_half(self):
        line = (
            "Chance on hit: Hurl spikes at the target, dealing 45 Physical damage "
            "and jumping to 1 additional nearby enemy. Each jump reduces the damage by 50%."
        )
        pts, _why = score(6681, line, "ROGUE", "combat")
        self.assertAlmostEqual(pts, 2.31, places=2)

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
        self.assertAlmostEqual(ret, 1.85, places=2)
        self.assertGreater(combat, ret)
        enh, _why = score(11815, line, "SHAMAN", "enhancement", 60)
        arms, _why = score(11815, line, "WARRIOR", "arms", 60)
        self.assertAlmostEqual(enh, ret, places=2)
        self.assertAlmostEqual(arms, ret, places=2)
        low = line.lower()
        item = dict(ITEMS["11815"])
        item["id"] = 11815
        self.assertEqual(review.stated_chance(low), 0.01)
        self.assertEqual(review.cooldown_seconds(low), 2.0)
        ret_rate = review.proc_rate(low, 0.01, 2.6, "retribution", item, "PALADIN")
        combat_rate = review.proc_rate(low, 0.01, 2.6, "combat", item, "ROGUE")
        self.assertAlmostEqual(ret_rate, 0.677, places=3)
        self.assertGreater(combat_rate, ret_rate)

    def test_iceblade_frost_is_the_same_for_arms_and_enhancement(self):
        item = dict(ITEMS["13952"])
        item["id"] = 13952
        lines = review.review_effect_lines(13952, item)
        arms = 0.0
        enh = 0.0
        for line in lines:
            arms += score(13952, line, "WARRIOR", "arms", 60)[0]
            enh += score(13952, line, "SHAMAN", "enhancement", 60)[0]
        self.assertAlmostEqual(arms, 24.02, places=2)
        self.assertAlmostEqual(enh, arms, places=2)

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
