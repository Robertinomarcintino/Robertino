"""python3 -m extdata  ->  prints the ext data hash (metadata only; verifies stored files against the manifest)."""
from . import ext_data_hash

print("ext_data_hash=%s" % ext_data_hash())
