import json, os, sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

# verdicts recorded by looking at each image + reading the question
# ok      = answer key correct, image supports the question
# wrong   = answer key incorrect
# weak    = key defensible but the mapping is a stretch
# ambig   = question itself is ambiguous
# mismatch= key may be right but the image does not show what the question needs
# unverif = the image is too small / rotated / blurred to read
V = {
 1:('ok','NH4+ donates a proton -> acid'),
 2:('ok','mvr = nh/2pi quantises angular momentum'),
 3:('ok','CaCO3 -> CaO + CO2 is the lime kiln reaction'),
 4:('ok','gas particles: weakest intermolecular attraction'),
 5:('ok','Haber process figure states 200-250 atm'),
 6:('ok','sugar is molecular, does not dissociate'),
 7:('ok','0.5 L x 0.2 M x 40 = 4 g'),
 8:('ok','across a period atomic radius decreases; figure agrees'),
 9:('ok','group 1 has one valence electron'),
 10:('ok','water oxygen has two lone pairs'),
 11:('ambig','"bijarito" is ambiguous for Mg + H2SO4; B (H) defensible, so is oxidised Mg'),
 12:('ok','blast furnace, caption says iron extraction'),
 13:('ok','ethylene -> polythene is polymerisation'),
 14:('ok','nu denotes frequency'),
 15:('ok','drav = the substance that dissolves'),
 16:('ok','H-H is a covalent bond'),
 17:('ok','the Bohr equation is Plancks'),
 18:('ok','Na2CO3 + 2HCl -> 2NaCl + H2O + CO2 balances'),
 19:('ok','triple > double > single'),
 20:('ok','NH3 is alkaline, turns red litmus blue'),
 21:('ok','O-O is the weakest of the four'),
 22:('ok','mineral resources come from the crust'),
 23:('ok','gas compresses because of large empty space'),
 24:('ok','reflection angle tracks incidence angle'),
 25:('mismatch','image is a THERMOMETER (sthri bostu, somoy). No points A or C, no expansion.'),
 26:('ok','circuit (b) labels R1=5 R2=10 R3=15 R4=20'),
 27:('weak','figure shows liquid incompressibility; Boyle is a gas law. Analogous at best.'),
 28:('ok','y axis reads temperature (C)'),
 29:('ok','positions (1) and (9) both marked v = 0'),
 30:('ok','(T2 - T1) is the temperature change'),
 31:('ok','constructive interference needs 2n pi'),
 32:('ok','regelation experiment -> skating on ice'),
 33:('unverif','image stored rotated 90 deg; cannot map "third figure" / top-bottom terminal'),
 34:('mismatch','image is an EMPTY recording table, headers only. There is no graph to read.'),
 35:('ok','R is the molar gas constant'),
 36:('ok','TK = TC + 273.15'),
 37:('ok','rough surface -> irregular reflection'),
 38:('wrong','table rows are services 95/5, education 82/12, illiteracy 81/8. '
             'NO defence or military row, so GT=D is unsupported.'),
 39:('unverif','solar system at 355x283; Mercury and Earth orbits are not separable'),
 40:('ok','progress of women into paid work'),
 41:('unverif','BGS_Page_30(2).jpg is too blurred to identify the stimulus'),
 42:('ok','Golgi is most developed in animal cells'),
 43:('ok','group AB carries both antigens and no antibody'),
 44:('ok','the large front bone below the knee is the tibia'),
 45:('ok','prophase ends with two chromatids per chromosome'),
 46:('ok','cranial sutures are fixed joints'),
 47:('ok','no deciduous premolars'),
 48:('ok','pancreas is both exocrine and endocrine'),
 49:('ok','reverse transcriptase makes HIV a retrovirus'),
 50:('ok','histone is the core protein of the chromatin network'),
 51:('ok','mitosis runs from zygote to full child'),
 52:('ok','favourable traits survive and spread'),
 53:('ok','anaphase: chromatids move to opposite poles'),
 54:('ok','nitrogen shortage stops chlorophyll synthesis'),
 55:('ok','collecting duct -> pelvis -> ureter -> bladder -> urethra'),
 56:('ok','Acquired Immune Deficiency Syndrome'),
 57:('ok','goitre from iodine-poor soil and water'),
 58:('ok','self-pollination figure; mustard is a standard example'),
 59:('ok','the long fibre is the axon'),
 60:('ok','Casparian strip'),
 61:('ok','squamous cells are flat with a large nucleus'),
 62:('ok','thalamus / receptacle'),
 63:('ok','10 g protein x 4 + 5 g fat x 9 = 85'),
 64:('ok','endothermic, temperature falls'),
 65:('ok','reflection angle 30 degrees'),
}

# rows judged on the answer key alone (standard subject knowledge, figure not needed)
KEY_ONLY = {6,7,10,14,15,16,17,18,19,20,21,22,23,24,30,31,35,36,37,
            42,43,44,46,47,48,49,50,51,52,54,55,56,57,59,60,61,62,
            40,45,63,64,65}
# rows where the figure was opened and checked for grounding
IMG_CHECKED = {1,2,3,4,5,8,9,11,12,13,25,26,27,28,29,32,33,34,38,39,41,58}

man = json.load(open(r'pipeline\out\audit_sample.json', encoding='utf-8'))
out = []
for a in man:
    n = a['n']
    verdict, note = V[n]
    out.append({**a, 'verdict': verdict, 'note': note,
                'image_checked': n in IMG_CHECKED})

json.dump(out, open(r'bangla_audit\audit\verdicts.json', 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)

from collections import Counter, defaultdict
print('=' * 92)
print('ANSWER-KEY VERDICTS  (65 sampled, seed 20261005, proportional by contributor)')
print('=' * 92)
c = Counter(v['verdict'] for v in out)
for k, n in c.most_common():
    print(f'  {k:<10} {n:>3}   {n/len(out)*100:5.1f}%')

print()
print('BY CONTRIBUTOR (answer key only)')
print('-' * 92)
byw = defaultdict(Counter)
for v in out:
    byw[v['who']][v['verdict']] += 1
for w in sorted(byw):
    tot = sum(byw[w].values())
    bad = byw[w]['wrong']
    mark = '  <-- needs attention' if bad else ''
    print(f'  {w:<10} {tot:>3} sampled   wrong: {bad}   '
          f'other flags: {byw[w]["ambig"]+byw[w]["weak"]}{mark}')

print()
print('IMAGE-TO-QUESTION GROUNDING  (figures opened and looked at)')
print('-' * 92)
ic = [v for v in out if v['image_checked']]
g = Counter(v['verdict'] for v in ic)
print(f'  {len(ic)} images opened')
for k, n in g.most_common():
    print(f'    {k:<10} {n:>3}   {n/len(ic)*100:5.1f}%')
print()
print('  defects that only looking can catch:')
for v in ic:
    if v['verdict'] in ('mismatch', 'unverif'):
        print(f"    #{v['n']:02d} {v['who']:<7} {v['image_file']:<30} {v['verdict']}")
        print(f"         {v['note']}")

print()
print('=' * 92)
err = byw['Jinar']['wrong'] + byw['Maria']['wrong'] + byw['Nuha']['wrong'] \
    + byw['abdullah']['wrong']
tot = len(out)
print(f'KEY ERROR RATE excluding Meem: {err}/{tot - byw["Meem"]["wrong"]-byw["Meem"]["ambig"]-byw["Meem"]["weak"]-byw["Meem"]["unverif"]}')