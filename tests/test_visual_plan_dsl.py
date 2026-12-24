"""Private DSL validation bench, entirely fictional visual examples."""
import copy,hashlib,json,unittest
from fatovia.visual_plan import compile_plan,plan_digest,SCHEMA

def obj(i,shape,pos,scale,color,**extra):
    return dict(id=i,shape=shape,position=pos,scale=scale,color=color,**extra)
def box(i,pos,scale,color,**extra):return obj(i,"box",pos,scale,color,**extra)
def cylinder(i,pos,scale,color,**extra):return obj(i,"cylinder",pos,scale,color,**extra)
def motion(offset,duration=1.8,rotation=[0,0,0]):return dict(offset=offset,duration=duration,rotation=rotation)
def shot(id,index,intent,objects,bg="9eaca8",camera=None):
    return dict(id=id,start_word=index,intent=intent,background=bg,camera=camera or dict(start=[0,.1,7],end=[0,.1,6.8],focal=2.1),objects=objects)
def street():
    return [box("floor",[0,-1.55,0],[5,.08,5],"717f85"),box("wall",[0,.4,-4],[5,3,.08],"a4bec0"),
            box("curb",[0,-1.42,-1.3],[5,.06,.18],"e1e1ce"),box("road_line",[0,-1.45,1.0],[.07,.02,2],"ede0bc")]
def bus(prefix,x,moving=False):
    shift=dict(motion=motion([1.45,0,0])) if moving else {}
    a=[box(prefix+"_body",[x,-.48,.1],[1.2,.69,.48],"356f80",**shift),
       box(prefix+"_windows",[x,-.21,.59],[1.03,.22,.02],"b6dbdf",**shift),
       box(prefix+"_roof",[x,.23,.1],[1.20,.06,.47],"d5e5de",**shift)]
    for i,dx in enumerate((-.75,.75)):
        a.append(cylinder(prefix+"_wheel"+str(i),[x+dx,-1.09,.43],[.26,.26,.15],"34454b",**shift))
    return a
def room():
    return [box("wall",[0,.3,-3.9],[5,4,.07],"b7b6a6"),box("floor",[0,-1.65,0],[5,.07,5],"878d77"),
            box("counter",[0,-.75,0],[1.7,.11,.81],"b49674"),
            box("leg_l",[-1.45,-1.18,0],[.07,.40,.65],"796858"),
            box("leg_r",[1.45,-1.18,0],[.07,.40,.65],"796858")]
TRANSIT_SCRIPT="O ônibus se aproxima da parada. A pessoa verifica o acesso. O caminho precisa conectar a rua à entrada."
ENERGY_SCRIPT="A conta chega em casa. O medidor registra o consumo. O caminho da energia até a lâmpada aparece."
TRANSIT=dict(schema=SCHEMA,shots=[
 shot("approach",0,"Ônibus se aproxima, ponto de ônibus no percurso",street()+bus("bus",-1.25,True)+[
 box("post",[1.5,-.35,-.4],[.05,1.1,.05],"a7bdaf"),box("sign",[1.5,.70,-.39],[.29,.23,.04],"4d8a87",label="PARADA")]),
 shot("stop",6,"Abrigo e área de embarque; mostra o espaço",street()+[
 box("pillar_l",[-1.30,-.14,-.55],[.07,1.36,.07],"526f70"),
 box("pillar_r",[1.30,-.14,-.55],[.07,1.36,.07],"526f70"),
 box("roof",[0,1.27,-.55],[1.45,.09,.75],"567978"),
 box("bench",[0,-.82,-.62],[1.0,.09,.30],"b9ad88"),
 box("sign2",[0,1.02,-.40],[.50,.18,.04],"d8e5d4",label="EMBARQUE")],camera=dict(start=[-.8,.1,7],end=[.5,.1,6.8],focal=2.1)),
 shot("ramp",11,"A rampa se desloca em direção à calçada",street()+bus("arrived",.25)+[
 box("ramp_plate",[.25,-1.03,.88],[.65,.06,.32],"c8c8b4",motion=motion([0,-.22,.60],1.8,rotation=[-.30,0,0]))])])
ENERGY=dict(schema=SCHEMA,shots=[
 shot("bill",0,"A conta desliza sobre a mesa da casa",room()+[
 box("bill_doc",[.15,.2,.6],[.70,.91,.025],"e9e8d8",label="CONTA",motion=motion([-.4,-.15,0],1.4)),
 cylinder("cup",[1.22,-.37,.13],[.22,.22,.31],"7c9872",rotation=[1.57,0,0])],bg="b8ad90"),
 shot("meter",5,"Medidor e ponteiro destacam a medição, sem valor inventado",room()+[
 box("meter_case",[0,.3,.4],[.92,.9,.16],"717e73"),cylinder("dial",[0,.43,.63],[.50,.50,.04],"e9e6d1"),
 box("needle",[0,.43,.71],[.035,.35,.02],"526c62",motion=motion([0,0,0],2,rotation=[0,0,-1.2]))],bg="c2bd99"),
 shot("lamp",10,"A lâmpada se aproxima do encaixe, fluxo visível por objetos",room()+[
 cylinder("base",[0,-.45,.4],[.33,.33,.09],"59786c",rotation=[1.57,0,0]),
 cylinder("stem",[0,.05,.4],[.07,.07,.36],"5f7e70",rotation=[1.57,0,0]),
 obj("bulb","sphere",[0,.76,.4],[.38,.47,.38],"eee1a4",motion=motion([0,-.18,0],1.2)),
 box("switch",[1.25,-.45,.4],[.23,.13,.25],"b9c7a1")],bg="bdb199")])
class TestVisualPlan(unittest.TestCase):
    def test_two_domains_no_code(self):
        for script,draft in [(TRANSIT_SCRIPT,TRANSIT),(ENERGY_SCRIPT,ENERGY)]:
            p=compile_plan(draft,script)
            self.assertEqual(p["script_sha256"],hashlib.sha256(script.encode()).hexdigest())
            self.assertEqual(len(p["scenes"]),3)
            self.assertEqual(plan_digest(p),plan_digest(compile_plan(copy.deepcopy(draft),script)))
        self.assertNotEqual(plan_digest(compile_plan(TRANSIT,TRANSIT_SCRIPT)),plan_digest(compile_plan(ENERGY,ENERGY_SCRIPT)))
    def test_reject_executable_fields_and_unknown_shape(self):
        for field,value in [("code","import os"),("shape","python"),("asset","https://example.com/file")]:
            d=copy.deepcopy(TRANSIT);d["shots"][0]["objects"][0][field]=value
            with self.assertRaises(ValueError):compile_plan(d,TRANSIT_SCRIPT)
    def test_reject_out_of_bounds_and_duplicate_shot(self):
        for field,value in [("scale",[0,1,1]),("position",[999,0,0]),("motion",{"offset":[0,200,0],"rotation":[0,0,0],"duration":1})]:
            d=copy.deepcopy(TRANSIT);d["shots"][0]["objects"][0][field]=value
            with self.assertRaises(ValueError):compile_plan(d,TRANSIT_SCRIPT)
        d=copy.deepcopy(TRANSIT);d["shots"][1]["start_word"]=0
        with self.assertRaises(ValueError):compile_plan(d,TRANSIT_SCRIPT)
    def test_reject_unknown_text_fields(self):
        d=copy.deepcopy(ENERGY);d["shots"][0]["objects"][-2]["label"]="../private"
        with self.assertRaises(ValueError):compile_plan(d,ENERGY_SCRIPT)
    def test_reject_non_number_and_nan(self):
        for x in [True,float("nan"),"1"]:
            d=copy.deepcopy(TRANSIT);d["shots"][0]["camera"]["focal"]=x
            with self.assertRaises(ValueError):compile_plan(d,TRANSIT_SCRIPT)

    def test_focus_is_optional_and_must_refer_to_existing_object(self):
        d=copy.deepcopy(TRANSIT);d["shots"][0]["focus"]=["bus_body","bus_windows"]
        p=compile_plan(d,TRANSIT_SCRIPT)
        self.assertEqual(p["shot_specs"]["approach"]["focus"],["bus_body","bus_windows"])
        for bad in [["missing"],["bus_body","bus_body"],"bus_body"]:
            d["shots"][0]["focus"]=bad
            with self.assertRaises(ValueError):compile_plan(d,TRANSIT_SCRIPT)

    def test_component_variants_and_props_are_strict(self):
        data=copy.deepcopy(TRANSIT)
        p=obj("passenger","person",[0,0,0],[1.2,1.8,1.1],"57818a",
              style=dict(skin="c38e66",hair="494139",age="older_adult",body="regular",
                         haircut="short",gesture="check_phone",expression="concerned"))
        data["shots"][0]["objects"].append(p)
        compiled=compile_plan(data,TRANSIT_SCRIPT)
        self.assertEqual(compiled["shot_specs"]["approach"]["objects"][-1]["style"]["prop"],"phone")
        for k,v in [("age","unknown"),("prop","https://example.com/img"),("gesture","exec"),("unexpected","yes")]:
            bad=copy.deepcopy(data)
            bad["shots"][0]["objects"][-1]["style"][k]=v
            with self.assertRaises(ValueError):compile_plan(bad,TRANSIT_SCRIPT)

    def test_component_cost_cannot_be_hidden(self):
        data=copy.deepcopy(TRANSIT)
        data["shots"][0]["objects"]=[obj("person"+str(i),"person",[0,0,0],[1,1,1],"57818a",
            style=dict(skin="c38e66",hair="494139",age="adult",body="regular",
            haircut="short",gesture="wait",expression="calm")) for i in range(11)]
        with self.assertRaises(ValueError):compile_plan(data,TRANSIT_SCRIPT)
