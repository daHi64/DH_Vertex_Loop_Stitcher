bl_info = {
    "name": "DH_Vertex/Loop Stitcher", 
    "author": "Dahi64",
    "version": (1, 5),
    "blender": (3, 0, 0),
    "location": "View3D > Sidebar > DH Tools",
    "description": "Multi-object vertex and loop stitching with active highlight.",
    "category": "Mesh",
}

import bpy
from bpy.app.translations import pgettext_iface as _
import bmesh
import mathutils
import gpu
from gpu_extras.batch import batch_for_shader


# =========================================================
# GPU 描画ハンドラー
# =========================================================

draw_handler_handle = None


def draw_active_highlight():

    context = bpy.context

    if not context:
        return

    if context.mode != 'EDIT_MESH':
        return

    if not getattr(context.scene, "dh_snap_highlight", True):
        return

    active_obj = context.active_object

    if not active_obj:
        return

    if active_obj.type != 'MESH':
        return

    if not active_obj.data.is_editmode:
        return

    objects = context.objects_in_mode

    if len(objects) < 2:
        return

    bm = bmesh.from_edit_mesh(active_obj.data)

    coords = []
    mw = active_obj.matrix_world

    for e in bm.edges:

        if e.select:
            coords.append(mw @ e.verts[0].co)
            coords.append(mw @ e.verts[1].co)

    if not coords:
        return

    try:
        shader = gpu.shader.from_builtin('UNIFORM_COLOR')
    except:
        shader = gpu.shader.from_builtin('3D_UNIFORM_COLOR')

    batch = batch_for_shader(shader, 'LINES', {"pos": coords})

    gpu.state.blend_set('ALPHA')

    try:

        try:
            gpu.state.line_width_set(8.0)
        except:
            pass

        shader.bind()
        shader.uniform_float("color", (0.0, 1.0, 1.0, 1.0))

        batch.draw(shader)

    finally:

        try:
            gpu.state.line_width_set(8.0)
        except:
            pass

        gpu.state.blend_set('NONE')


# =========================================================
# Snap Operator
# =========================================================

class DH_OT_snap_vertices(bpy.types.Operator):
    bl_idname = "mesh.dh_snap_vertices"
    bl_label = _("DH_Vertex/Loop Stitcher")
    bl_description = _("Stitch selected vertices or loops across objects")
    bl_options = {'REGISTER', 'UNDO'}

    snap_mode: bpy.props.EnumProperty(
        items=[
            ('FIRST', _("First"), ""),
            ('LAST', _("Last"), ""),
            ('MIDPOINT', _("Midpoint"), ""),
        ],
        name=_("Snap Mode"),
        default='MIDPOINT'
    )

    @classmethod
    def poll(cls, context):

        return (
            context.mode == 'EDIT_MESH' and
            context.active_object and
            context.active_object.type == 'MESH'
        )

    def execute(self, context):

        objects = context.objects_in_mode

        if not objects:
            return {'CANCELLED'}

        active_verts = []
        other_verts = []

        bmeshes = {}

        # =================================================
        # 頂点収集
        # =================================================

        for obj in objects:

            if obj.type != 'MESH':
                continue

            if not obj.data.is_editmode:
                continue

            bm = bmesh.from_edit_mesh(obj.data)

            bmeshes[obj] = bm

            for v in bm.verts:

                if not v.select:
                    continue

                item = {
                    'obj': obj,
                    'v': v,
                    'global_co': obj.matrix_world @ v.co
                }

                if obj == context.active_object:
                    active_verts.append(item)
                else:
                    other_verts.append(item)

        total_selected = len(active_verts) + len(other_verts)

        if total_selected < 2:
            self.report({'WARNING'}, _("Please select at least two vertices."))
            return {'CANCELLED'}

        # =================================================
        # ループ順序取得
        # =================================================

        def get_sorted_loop(verts, bm):

            if not verts:
                return []

            vert_set = {item['v'] for item in verts}

            adj = {v: [] for v in vert_set}

            for e in bm.edges:

                if not e.select:
                    continue

                v1 = e.verts[0]
                v2 = e.verts[1]

                if v1 in vert_set and v2 in vert_set:
                    adj[v1].append(v2)
                    adj[v2].append(v1)

            endpoints = [v for v in vert_set if len(adj[v]) <= 1]

            # 開ループ
            if endpoints:
                start_v = endpoints[0]

            # 閉ループ
            else:
                start_v = min(vert_set, key=lambda v: v.index)

            sorted_v = []
            visited = set()

            curr = start_v

            while curr:

                sorted_v.append(curr)
                visited.add(curr)

                next_v = None

                for n in adj[curr]:

                    if n not in visited:
                        next_v = n
                        break

                curr = next_v

            v_to_item = {
                item['v']: item
                for item in verts
            }

            sorted_items = [
                v_to_item[v]
                for v in sorted_v
            ]

            # 未訪問頂点保険
            for item in verts:

                if item['v'] not in visited:
                    sorted_items.append(item)

            return sorted_items

        # =================================================
        # Active がない場合
        # =================================================

        if not active_verts or not other_verts:

            target_co = mathutils.Vector((0, 0, 0))

            all_verts = active_verts + other_verts

            for item in all_verts:
                target_co += item['global_co']

            target_co /= len(all_verts)

            for item in all_verts:
                item['target_co'] = target_co

        else:

            active_sorted = get_sorted_loop(
                active_verts,
                bmeshes[context.active_object]
            )

            other_sorted = []

            for obj in objects:

                if obj == context.active_object:
                    continue

                if obj.type != 'MESH':
                    continue

                obj_verts = [
                    item for item in other_verts
                    if item['obj'] == obj
                ]

                if obj_verts:

                    other_sorted.extend(
                        get_sorted_loop(
                            obj_verts,
                            bmeshes[obj]
                        )
                    )

            # =================================================
            # 逆方向自動補正
            # =================================================

            if len(active_sorted) > 1 and len(other_sorted) > 1:

                dist_normal = (
                    active_sorted[0]['global_co'] -
                    other_sorted[0]['global_co']
                ).length

                dist_reversed = (
                    active_sorted[0]['global_co'] -
                    other_sorted[-1]['global_co']
                ).length

                if dist_reversed < dist_normal:
                    other_sorted.reverse()

            # =================================================
            # 頂点数差警告
            # =================================================

            min_count = min(
                len(active_sorted),
                len(other_sorted)
            )

            if min_count > 0:

                ratio = max(
                    len(active_sorted),
                    len(other_sorted)
                ) / min_count

                if ratio > 3:
                    self.report(
                        {'WARNING'},
                        _("Vertex count difference is too large.")
                    )

            # =================================================
            # 初期化
            # =================================================

            for item in active_sorted + other_sorted:
                item['target_co'] = item['global_co'].copy()

            # =================================================
            # ペアリング
            # =================================================

            max_len = max(
                len(active_sorted),
                len(other_sorted)
            )

            for i in range(max_len):

                a_idx = min(i, len(active_sorted) - 1)
                o_idx = min(i, len(other_sorted) - 1)

                a_item = active_sorted[a_idx]
                o_item = other_sorted[o_idx]

                # LAST
                if self.snap_mode == 'LAST':

                    o_item['target_co'] = a_item['global_co']

                # FIRST
                elif self.snap_mode == 'FIRST':

                    a_item['target_co'] = o_item['global_co']

                # MIDPOINT
                elif self.snap_mode == 'MIDPOINT':

                    mid_co = (
                        a_item['global_co'] +
                        o_item['global_co']
                    ) / 2.0

                    a_item['target_co'] = mid_co
                    o_item['target_co'] = mid_co

        # =================================================
        # 適用
        # =================================================

        for item in active_verts + other_verts:

            obj = item['obj']
            v = item['v']

            v.co = (
                obj.matrix_world.inverted() @
                item['target_co']
            )

        # 更新
        for obj, bm in bmeshes.items():

            bmesh.update_edit_mesh(
                obj.data,
                loop_triangles=False,
                destructive=False
            )

        return {'FINISHED'}


# =========================================================
# UI Panel
# =========================================================

class DH_PT_snap_panel(bpy.types.Panel):
    bl_idname = "DH_PT_snap_panel"
    bl_label = _("Vertex/Loop Stitcher")
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = _('DH_Tools')

    def draw(self, context):

        layout = self.layout

        if context.mode != 'EDIT_MESH':

            layout.label(text=_("Available in Edit Mode (Stitcher)"))
            return

        # ハイライト
        layout.prop(
            context.scene,
            "dh_snap_highlight",
            text=_("Highlight active loop in cyan"),
            toggle=True
        )

        layout.separator()

        # =================================================
        # 横並びボタン
        # =================================================

        row = layout.row(align=True)

        # 最初
        op_first = row.operator(
            "mesh.dh_snap_vertices",
            text=_("Stitch to First"),
            icon='TRIA_UP_BAR'
        )
        op_first.snap_mode = 'FIRST'

        # 最後
        op_last = row.operator(
            "mesh.dh_snap_vertices",
            text=_("Stitch to Active"),
            icon='TRIA_DOWN_BAR'
        )
        op_last.snap_mode = 'LAST'

        # 中点
        op_mid = row.operator(
            "mesh.dh_snap_vertices",
            text=_("Midpoint (Stitch)"),
            icon='SNAP_MIDPOINT'
        )
        op_mid.snap_mode = 'MIDPOINT'


# =========================================================
# Register
# =========================================================

classes = (
    DH_OT_snap_vertices,
    DH_PT_snap_panel,
)


def register():

    for cls in classes:
        bpy.utils.register_class(cls)

    bpy.types.Scene.dh_snap_highlight = bpy.props.BoolProperty(
        name=_("Highlight Active Loop"),
        default=True
    )

    global draw_handler_handle

    if draw_handler_handle is None:

        draw_handler_handle = bpy.types.SpaceView3D.draw_handler_add(
            draw_active_highlight,
            (),
            'WINDOW',
            'POST_VIEW'
        )


def unregister():

    global draw_handler_handle

    if draw_handler_handle is not None:

        bpy.types.SpaceView3D.draw_handler_remove(
            draw_handler_handle,
            'WINDOW'
        )

        draw_handler_handle = None

    if hasattr(bpy.types.Scene, "dh_snap_highlight"):
        del bpy.types.Scene.dh_snap_highlight

    for cls in reversed(classes):
        bpy.utils.unregister_class(cls)


if __name__ == "__main__":
    register()