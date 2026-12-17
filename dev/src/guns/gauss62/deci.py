import numpy as np, pymeshlab as ml, sys
d=np.load('fit.npz'); V,F,uv=d['V'].astype(float),d['F'],d['uv']
ms=ml.MeshSet(); ms.add_mesh(ml.Mesh(vertex_matrix=V,face_matrix=F,v_tex_coords_matrix=uv))
ms.compute_texcoord_transfer_vertex_to_wedge(); ms.meshing_remove_duplicate_vertices()
m=ms.current_mesh(); print(m.vertex_number(),m.face_number())
ms.meshing_decimation_quadric_edge_collapse_with_texture(targetfacenum=int(sys.argv[1]),qualitythr=.3,extratcoordw=1.0,preserveboundary=True,preservenormal=True,optimalplacement=True,planarquadric=True)
m=ms.current_mesh(); print(m.vertex_number(),m.face_number())
P=m.vertex_matrix(); I=m.face_matrix(); W=m.wedge_tex_coord_matrix().reshape(-1,3,2)
np.savez('low.npz',P=P,I=I,W=W)
