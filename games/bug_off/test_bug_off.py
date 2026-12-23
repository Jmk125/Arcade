"""Regression checks for field objectives, isolated practice and boss encounters."""
import itertools
import random
import unittest

import game as G
import drills


def path(start, goal, edges):
    routes = {start: ""}
    queue = [start]
    for p in queue:
        if p==goal:
            return routes[p]
        for d,q in edges(p):
            if q not in routes:
                routes[q] = routes[p]+d
                queue.append(q)
    raise AssertionError("No route")


def pipe_route(b):
    # Search for a continuous route using only each pipe's shape.
    def visit(x,y,d,used):
        if (x,y)==(b.n,b.exit):
            return used
        if not (0<=x<b.n and 0<=y<b.n):
            return
        i = y*b.n+x
        if i in used:
            return
        for turn in range(4):
            mask = b.pipes[i]
            inlet = 1<<((d+2)%4)
            if mask&inlet:
                out = (mask^inlet).bit_length()-1
                dx,dy = drills.VECTORS[out]
                answer = visit(x+dx,y+dy,out,{**used,i:turn})
                if answer:
                    for _ in range(4-turn):
                        b.rotate(i)
                    return answer
            b.rotate(i)
    return visit(0,b.entry,1,{})


def solve(academy):
    o = academy.terminal
    def send(**inp):
        academy.update(.01,inp)
        academy.update(.01,{})
    def fire(d):
        send(fp=[d])
    def move(d):
        dx,dy = drills.DIR[d]
        send(mx=dx,my=dy)
    def select(i):
        while b.cursor%b.cols!=i%b.cols:
            move("r")
        while b.cursor//b.cols!=i//b.cols:
            move("d")
    def wait():
        for _ in range(30):
            academy.update(.05,{})
    k = o.kind
    if k in drills.lab.LESSONS:
        b=o.board
        if k in drills.lab.PICK:
            for _ in range(b.rounds):
                fire("ulrd"[b.choices.index(b.answer)])
                wait()
                fire("r")
            return
        if k in drills.lab.SELECT:
            idx=[b.answer] if k=="diagnose" else b.answer
            for i in idx:
                while b.cursor!=i:move("r")
                fire("d")
        elif k in ("triangulate","shadow"):
            for i,d in enumerate("rd"):
                for _ in range(9):
                    if b.values[i]==b.answer[i]:break
                    move(d)
        elif k=="trajectory":
            for _ in range(100):
                if b.values==b.answer:break
                move("r" if b.values[0]<b.answer[0] else "l")
        else:
            for i,val in enumerate(b.answer):
                for _ in b.options[i]:
                    if b.values[i]==val:break
                    move("u")
                move("r")
        fire("r")
        wait()
        return
    if k=="hack":
        for d in o.seq:
            fire(d)
        return
    if k=="math":
        for _ in range(o.need):
            fire(next(d for d,v in o.choices.items() if v==o.ans))
        return
    if k=="memory":
        for _ in range(o.rounds):
            for _ in range(300):
                if o.state=="input":
                    break
                academy.update(.05,{})
            for d in o.seq[:]:
                fire(d)
        return
    if k=="slide":
        for d in o.sol:
            fire(d)
        wait()
        return
    if k=="maze":
        def edges(p):
            for d in o.open[p]:
                dx,dy = G.DIR_VEC[d]
                yield d,(p[0]+dx,p[1]+dy)
        for d in path((0,0),(o.cols-1,o.rows-1),edges):
            fire(d)
        wait()
        return

    b = o.board
    if k=="shape":
        for _ in range(b.rounds):
            academy.update(.01,{})
            for index,(cells,spot) in b.solution.items():
                while b.cursor!=index:
                    fire("r")
                while b.pieces[index]!=cells:
                    fire("u")
                while b.x!=spot[0]:
                    move("r" if spot[0]>b.x else "l")
                while b.y!=spot[1]:
                    move("d" if spot[1]>b.y else "u")
                fire("d")
            wait()
        return
    if k=="sequence":
        select(b.choices.index(b.answer))
        fire("r")
        return
    if k=="flip":
        for i in b.scramble:
            select(i)
            fire("d")
        fire("r")
        return
    if k=="drone":
        def edges(p):
            for d,delta in (("r",1),("d",b.n)):
                if d=="r" and p%b.n==b.n-1:
                    continue
                if p+delta<b.n*b.n and p+delta not in b.walls:
                    yield d,p+delta
        academy.update(.01,{})
        for d in path(0,b.n*b.n-1,edges):
            move(d)
        fire("r")
        wait()
        wait()
        return
    if k=="alien":
        select(b.choices.index(b.species))
    elif k=="code":
        for i,digit in enumerate(b.secret):
            select(i)
            for _ in range(digit-1):
                move("u")
    elif k=="pipe":
        for i,n in pipe_route(b).items():
            select(i)
            for _ in range(n):
                fire("d")
    elif k=="laser":
        start = b.mirrors.copy()
        for turns in itertools.product((False,True),repeat=len(start)):
            b.mirrors = dict(zip(start,turns))
            if b.beam()[1]:
                break
        b.mirrors = start.copy()
        for i,v in zip(start,turns):
            if start[i]!=v:
                select(i)
                fire("d")
    else:
        if k=="radar":
            tiles = b.blips
            wait()
            wait()
            wait()
        elif k=="mines":
            solutions = [set(c) for c in itertools.combinations(b.hidden,len(b.mines))
                         if all(len(drills.neighbors(i,b.n)&set(c))==v for i,v in b.clues.items())]
            assert solutions==[b.mines]
            tiles = solutions[0]
        else:
            for flags in itertools.product((False,True),repeat=b.cols):
                tiles = [i for i,v in enumerate(flags) if v]
                amount = sum(b.values[i] for i in tiles)
                if k=="cargo":
                    if sum(b.values)-amount==amount*b.arms[1]:
                        break
                elif amount==b.target and (k!="grid" or len(tiles)==b.need):
                    break
        for i in tiles:
            select(i)
            fire("d")
    fire("r")


class Tests(unittest.TestCase):
    def setUp(self):
        random.seed(228)

    def test_academy(self):
        # Real-time cartridges have separate input and completion tests in test_remote.
        for k in G.STANDARD:
            for level in (1,3,6):
                for _ in range(8):
                    with self.subTest(kind=k,level=level):
                        academy = G.Academy(k,level,lambda *a:None)
                        solve(academy)
                        self.assertTrue(academy.terminal.done)
                        self.assertIsNone(academy.player.hack)

    def test_abort(self):
        for k in G.LESSONS:
            a = G.Academy(k,1,lambda *a:None)
            a.update(.01,{})
            for _ in range(20):
                a.update(.05,{"act":True})
            self.assertIsNone(a.player.hack)
            self.assertFalse(a.terminal.done)

    def test_grid_output_only_on_check(self):
        a = G.Academy("grid",1,lambda *args: None)
        b = a.terminal.board
        b.values = [2,3,4,5,6,7]
        b.target = 6
        for i in (0,1):
            b.cursor = i
            a.update(.01,{"fp":["d"]})
            self.assertIsNone(b.submitted)
        a.update(.01,{"fp":["r"]})
        self.assertEqual(b.submitted,5)
        a.update(.01,{"fp":["d"]})
        self.assertIsNone(b.submitted)
        b.cursor = 2
        a.update(.01,{"fp":["d"]})
        self.assertIsNone(b.submitted)
        a.update(.01,{"fp":["r"]})
        self.assertEqual(b.submitted,6)
        self.assertTrue(a.terminal.done)

    def test_late_bombers_can_be_outrun(self):
        g = G.Game(1,seed=5)
        g.level = 10
        g.advance()
        # Include the maximum speed roll and lateral movement wobble.
        self.assertLess(G.ENEMY["bomber"]["spd"]*g.spm*1.1*(1+.35**2)**.5,168*.9)

    def test_mission_mix(self):
        g = G.Game(seed=9)
        seen = set()
        for level in range(1,101):
            g.level = level
            n = min(8,1+(level+2)//2)
            kinds = g.pick_kinds(n)
            self.assertEqual(len(set(kinds)),n)
            self.assertEqual(sum(k in G.BOSSES for k in kinds),int(level%3==0))
            self.assertTrue(1<=sum(k in G.PUZZLES for k in kinds)<=n//2)
            self.assertTrue(all(G.OBJ_MIN[k]<=level for k in kinds))
            seen.update(kinds)
        self.assertEqual(seen-{G.operations.LOCAL.get(g.theme["name"])},set(G.OBJ_KINDS))

    def test_boss_progression(self):
        g = G.Game(seed=6)
        p = g.players[0]
        queen_hp = G.BossObj(g,*g.start).boss.hp
        g.level = 3
        o = G.AncientObj(g,*g.start)
        g.objs = [o]
        self.assertTrue(o.usable())
        o.interact(p,True,True,.01)
        self.assertFalse(o.usable())
        o.update(1.2)
        self.assertEqual(len(o.parts),4)
        for arm in o.parts:
            g.upd_ancient(arm,.61)
        for arm in o.parts[:-1]:
            g.dmg_enemy(arm,9999)
        o.update(2)
        self.assertEqual(o.phase,"arms")
        g.dmg_enemy(o.parts[-1],9999)
        o.update(.01)
        o.update(1.2)
        self.assertEqual(o.phase,"head")
        g.upd_ancient(o.head,.61)
        hp = o.head.hp
        g.dmg_enemy(o.head,9999)
        o.update(.1)
        o.update(.1)
        self.assertEqual(g.ex_state,"ready")
        self.assertEqual(g.boss_wins,{k:int(k=="ancient") for k in G.BOSSES})
        g.level = 9
        q = G.BossObj(g,*g.start)
        self.assertEqual(q.boss.hp,queen_hp)
        g.dmg_enemy(q.boss,9999)
        q.update(.01)
        self.assertGreater(G.BossObj(g,*g.start).boss.hp,queen_hp)
        self.assertEqual(g.boss_part("ancient","abyss",*g.start).hp,hp*1.35)
        self.assertEqual(G.Game().boss_wins,dict.fromkeys(G.BOSSES,0))

    def test_legacy_guard_and_live_drills(self):
        for k in drills.CATALOG:
            g = G.Game(seed=1,cpu=True)
            p = g.players[0]
            g.phase = "play"
            p.pod = 0
            o = G.OBJ_CLASS[k](g,p.x,p.y)
            g.objs = [o]
            g.update(.016,[{"actp":True,"act":True}])
            self.assertIs(p.hack,o)
            for _ in range(46):
                g.update(.05,[{}])
            self.assertTrue(o.alarmed)
            self.assertLessEqual(o.alarm,0)
            self.assertIs(p.hack,o)
            o.cancel()
            self.assertIsNone(p.hack)

