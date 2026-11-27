import unittest, sys
from pathlib import Path
sys.path.insert(0,Path(__file__).parents[1].as_posix())
from storage import InMemoryDatabase, StoreError

class StorageTests(unittest.TestCase):
    def test_program_delete_does_not_change_case_snapshot(self):
        db=InMemoryDatabase(); p=db.create_program('P','1',''); c=db.create_collection('C',''); c=db.add_case(c['id'],{'name':'case','source':'1','expected':{'kind':'value','value':'1'},'description':''},1); db.delete_program(p['id'],1); self.assertEqual(c['cases'][0]['source'],'1')
    def test_failed_mutations_leave_state_unchanged(self):
        db=InMemoryDatabase(); p=db.create_program('P','1','')
        with self.assertRaises(StoreError): db.update_program(p['id'],'P','2','',2)
        self.assertEqual(db.get_program(p['id'])['source'],'1')
    def test_delete_collection_removes_cases(self):
        db=InMemoryDatabase(); c=db.create_collection('C',''); c=db.add_case(c['id'],{'name':'case','source':'1','expected':{'kind':'value','value':'1'},'description':''},1); db.delete_collection(c['id'],2); self.assertEqual(len(db.collections),0)

if __name__=='__main__': unittest.main()
