import unittest
from quota_acp import Relay, ROUTES, Startup


class StartupTests(unittest.TestCase):
    def test_confirmed_options_only(self):
        for success in (True,False):
            start=Startup(ROUTES[-1],delay=lambda seconds:None)
            self.assertIsNone(start.receive("band",{"id":1,"method":"session/new"}))
            reply={"id":1,"result":{"sessionId":"seat","configOptions":[]}}
            [(dest,req)]=start.receive("opencode",reply)
            self.assertEqual((dest,req["method"],req["params"]["value"]),("opencode","session/set_config_option",ROUTES[-1]))
            options=[{"id":"model","currentValue":ROUTES[-1] if success else "unknown"}]
            [(dest,answer)]=start.receive("opencode",{"id":req["id"],"result":{"configOptions":options}})
            self.assertEqual((dest,answer["id"]),("band",1))
            if success:
                self.assertEqual(answer["result"],{"sessionId":"seat","configOptions":options})
            else:
                self.assertIn("error",answer)

    def test_no_selection_during_a_prompt(self):
        start=Startup(ROUTES[-1])
        self.assertIsNone(start.receive("band",{"id":2,"method":"session/prompt"}))
        self.assertIsNone(start.receive("opencode",{"id":2,"result":{"sessionId":"seat"}}))


class ProviderTests(unittest.TestCase):
    def setUp(self):
        self.logs=[]
        self.r=Relay(lambda event,i: self.logs.append((event,i)))
        self.req={"method":"session/prompt","id":3,"params":{"sessionId":"s","prompt":["test"]}}
        self.err={"id":3,"error":{"code":-32603,"message":"Free usage limit reached"}}
        self.assertEqual(self.r.receive("band",self.req),[("opencode",self.req)])

    def test_order_on_explicit_quota_only(self):
        for route in ROUTES[1:]:
            [(dest,config)]=self.r.receive("opencode",self.err)
            self.assertEqual((dest,config["method"],config["params"]["value"]),
                             ("opencode","session/set_config_option",route))
            reply={"id":config["id"],"result":{"configOptions":[{"id":"model","currentValue":route}]}}
            self.assertEqual(self.r.receive("opencode",reply),[("opencode",self.req)])
        self.assertEqual(self.r.receive("opencode",self.err),[("band",self.err)])
        self.assertEqual(self.logs[-1],("no_more_routes",2))

    def test_start_at_last_available_route(self):
        relay=Relay(lambda event,i: self.logs.append((event,i)),ROUTES[-1])
        relay.receive("band",self.req)
        self.assertEqual(relay.receive("opencode",self.err),[("band",self.err)])
        self.assertEqual(self.logs,[("no_more_routes",2)])

    def test_no_replay_after_work(self):
        for kind in ("tool_call","tool_call_update","agent_message_chunk","agent_thought_chunk"):
            with self.subTest(kind=kind):
                self.setUp()
                event={"method":"session/update","params":{"update":{"sessionUpdate":kind}}}
                self.assertEqual(self.r.receive("opencode",event),[("band",event)])
                self.assertEqual(self.r.receive("opencode",self.err),[("band",self.err)])
                self.assertEqual(self.logs,[("preserved_partial",0)])

    def test_no_approval_injection(self):
        event={"id":3,"method":"session/request_permission","params":{}}
        self.assertEqual(self.r.receive("opencode",event),[("band",event)])
        self.assertEqual(self.r.receive("opencode",self.err),[("band",self.err)])

    def test_no_switch_on_output_or_other_errors(self):
        for msg in ({"id":3,"result":{"stopReason":"end_turn"}},
                    {"id":3,"error":{"message":"connection timed out"}},
                    {"id":3,"error":{"message":"not authorized"}}):
            self.setUp()
            self.assertEqual(self.r.receive("opencode",msg),[("band",msg)])
            self.assertFalse(self.logs)

    def test_no_retry_after_cancel_or_failed_selection(self):
        for cancel in (False,True):
            self.setUp()
            [(_,config)]=self.r.receive("opencode",self.err)
            response={"id":config["id"],"error":{"message":"model unavailable"}}
            if cancel:
                self.r.receive("band",{"method":"session/cancel"})
                response={"id":config["id"],"result":{"configOptions":[
                    {"id":"model","currentValue":ROUTES[1]}]}}
            self.assertEqual(self.r.receive("opencode",response),[("band",self.err)])
