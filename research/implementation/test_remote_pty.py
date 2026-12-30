"""Challenge attribution and observability without connecting to a peer."""
import unittest

from remote_pty_read import load, read, summary


class RemotePTY(unittest.TestCase):
    def test_complete_pairs(self):
        result = summary(read(load()))
        for path in ('direct','ssh-guest'):
            self.assertEqual(len(result[path]['prompt_ms']),3)
            self.assertEqual(result[path]['held'],2)
            self.assertEqual(result[path]['right_censored'],1)

    def test_pairing_and_cleanup(self):
        for field,value,reason in [('trial','mismatched','paired trial'),
                                   ('restored',False,'PTY cleanup')]:
            with self.subTest(field=field):
                data=load()
                data['cases'][1]['application'][field]=value
                with self.assertRaisesRegex(ValueError,reason):
                    read(data)
        with self.assertRaisesRegex(ValueError,'excluded setup'):
            read(load('E162'))

    def test_late_release_and_next_input(self):
        for field,value,reason in [('release_ns',1,'held origin'),('input',{'ns':1,'hex':''},'display clock')]:
            with self.subTest(field=field):
                data=load()
                data['cases'][3][field]=value
                with self.assertRaisesRegex(ValueError,reason):
                    read(data)
        data=load()
        case=data['cases'][3]
        case['application']['successor'][-1]['hex'] += '7a'
        with self.assertRaisesRegex(ValueError,'successor input'):
            read(data)

    def test_wrong_paint(self):
        data=load()
        case=data['cases'][0]
        case['paint']['pixel']=case['blank']['pixel']
        with self.assertRaisesRegex(ValueError,'first visible frame'):
            read(data)

    def test_prompt_cannot_be_credited_to_an_unobserved_parser(self):
        data=load()
        data['cases'][1]['parsed']['replies']=[]
        with self.assertRaisesRegex(ValueError,'parser origin'):
            read(data)

    def test_impossible_direct_return(self):
        data=load()
        case=data['cases'][0]
        case['application']['initial'][0]['ns']=case['application']['commit_ns']+1
        with self.assertRaisesRegex(ValueError,'direct causal edge'):
            read(data)

    def test_independent_guest_timebase(self):
        data=load()
        before=summary(read(data))
        for row in data['cases']:
            if row['path'] != 'ssh-guest':
                continue
            app=row['application']
            for key,value in app.items():
                if key.endswith('_ns') and value is not None:
                    app[key] += 10**16
            for key in ('start','initial','successor'):
                for event in app[key]:
                    event['ns'] += 10**16
        self.assertEqual(before,summary(read(data)))

    def test_impossible_guest_return_duration(self):
        data=load()
        case=data['cases'][1]
        case['application']['initial'][0]['ns']=case['application']['commit_ns']+1
        with self.assertRaisesRegex(ValueError,'guest interval containment'):
            read(data)
