"""Pure movement-quality math on motion buffers.

Jerk (smoothness), symmetry (L vs R delta), stability (hold variance), velocity.
No cv2, no state, no globals - input arrays -> numbers. Future: migrates to core/.
"""
