import sys, resource
from bbb import city, store

size = int(sys.argv[1])
p = store.Project("Valdoria" + str(size))
r = city.create(p, 0, "start", size)
print(city.compile_city(p, r))
print("RSS (KiB, Python)", resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
