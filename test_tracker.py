import unittest
import attendance_tracker as t

class TrackerTests(unittest.TestCase):
    def test_boundaries(self):
        for a,h,r,expected in [(0,0,75,'NO DATA'),(13,20,75,'SHORTAGE'),(15,20,75,'WARNING'),(16,20,75,'SAFE'),(20,20,99,'SAFE')]:
            self.assertEqual(t.get_status(a,h,r),expected)
    def test_recovery(self):
        self.assertEqual(t.classes_needed(13,20,75),8)
        self.assertEqual(t.classes_can_skip(18,20,75),4)
        self.assertEqual(t.what_if(13,20,8,0),75)
    def test_validation(self):
        subjects={'CTP':'Python'}; records=[]
        self.assertTrue(t.mark_attendance(subjects,records,'03-08-2026',' ctp ',' p ')[0])
        self.assertFalse(t.mark_attendance(subjects,records,'03-08-2026','CTP','A')[0])
        self.assertFalse(t.mark_attendance(subjects,records,'31-02-2026','CTP','P')[0])
        self.assertFalse(t.mark_attendance(subjects,records,'04-08-2026','BAD','P')[0])
    def test_object(self):
        obj=t.Subject('CTP','Python')
        for status in ['P','A','S']: obj.record(status)
        self.assertEqual((obj.held,obj.attended,obj.percentage()),(2,1,50))
    def test_uploaded_data(self):
        rows=t.analyse(t.load_subjects(),t.load_attendance(),75)
        self.assertEqual(t.overall_summary(rows)[:3],(100,79,79.0))

if __name__=='__main__': unittest.main()
