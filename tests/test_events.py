import unittest

from quoccv.events import Box, Review, associate, helmet_observation, in_scope


class CrowdedRoad(unittest.TestCase):
    bikes = [Box((0, 0, 100, 200), "rider", 0.9, 1), Box((50, 0, 150, 200), "rider", 0.8, 2)]

    def test_plate_between_two_bikes_abstains(self):
        plate = Box((65, 140, 85, 160), "plate", 0.95)
        self.assertEqual(associate(self.bikes, [plate], plates=True, groups=True), {1: [], 2: []})

    def test_two_plates_on_same_track(self):
        candidates = [Box((x, 142, x + 10, 152), "plate", 0.95) for x in (30, 52)]
        self.assertEqual(associate(self.bikes, candidates, plates=True, groups=True)[1], [])

    def test_covered_driver_bare_passenger_and_uncertain_head(self):
        driver = Box((18, 20, 42, 45), "with_helmet", 0.91)
        passenger = Box((43, 26, 60, 46), "without_helmet", 0.88)
        assigned = associate(self.bikes, [driver, passenger], groups=True)
        self.assertEqual(helmet_observation(assigned[1]), ("bare", 0.88))
        self.assertEqual(helmet_observation(assigned[2]), ("unknown", 0))
        conflicting = Box(driver.xyxy, "without_helmet", 0.89)
        self.assertEqual(helmet_observation([driver, conflicting])[0], "unknown")

    def test_missing_detections_cannot_trigger_an_alert(self):
        r = Review(1)
        for i in (0, 8, 9, 16):
            self.assertFalse(r.update(i, "bare", 0.95))
        for i in range(17, 23):
            self.assertFalse(r.update(i, "unknown", 0.0))

    def test_one_vote_per_frame_and_disagreement(self):
        r = Review(1)
        for i, text in enumerate(["29AB12345", "29AB12345", "29AB12346", "29AB12346"]):
            r.update(i, "bare", 0.9, (text, 0.95))
        self.assertEqual(r.first_alert, 2)
        self.assertEqual(r.plate(), ("", 0))
        with self.assertRaises(ValueError):
            r.update(3, "bare", 0.91)

    def test_agreement_near_event_survives_later_unrelated_reads(self):
        r = Review(1)
        for i in range(3):
            r.update(i, "bare", 0.91, ("29MĐ100001", 0.87))
        for i in range(30, 60):
            r.update(i, "unknown", 0.0, ("29AB12345", 0.95))
        self.assertEqual(r.plate(), ("29MĐ100001", 3))
        self.assertTrue(in_scope("29K64474"))
        self.assertFalse(in_scope("29A?12345"))

    def test_id_reacquisition_cannot_supply_the_previous_plate(self):
        r = Review(1)
        for i in range(3):
            r.update(i, "bare", 0.92)
        for i in (11, 12):
            self.assertFalse(r.update(i, "visible", 0.83, ("29AB12345", 0.91)))
        self.assertEqual(r.plate(), ("", 0))
        self.assertEqual(r.best_frame, 0)


if __name__ == "__main__":
    unittest.main()
