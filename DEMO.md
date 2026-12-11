# Demo, about 90 seconds

1. Say who it is for: a person reading a pollination study who would save the busiest flower.
2. Run `keystone web` and open http://127.0.0.1:8765.
3. Read the line: 47 of 174 networks. The first study shown is the largest gap, Isenbjerg, where Salix repens strands 31 insects and Potentilla erecta strands 16. Dryas octopetala has 28 visitors and strands 9 insects. Saxifraga aizoides has 25 visitors and strands 13.
4. Run `keystone remove M_PL_009 "Saxifraga aizoides"` and read two insect names.
5. Show Denmark, M_PL_047, where Salix repens leads both lists: 75 visitors, 31 stranded.
6. Run `keystone selftest`. The delete happens on a copy and the committed store stays as it was.
