import bpy
import bmesh
from mathutils import Vector

bl_info = {
    "name": "_ Z. Smart Origin Setter",
    "author": "Yame",
    "version": (1, 2),
    "blender": (4, 0, 0),
    "location": "View3D > Sidebar > Tool",
    "description": "Set origin smartly based on selection (cursor is restored afterwards)",
    "category": "Object",
}

class OBJECT_OT_smart_origin(bpy.types.Operator):
    """選択内容に応じて原点を移動（カーソルを一時的に使用）"""
    bl_idname = "object.smart_origin"
    bl_label = "スマート原点移動"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        obj = context.active_object
        if not obj:
            self.report({'WARNING'}, "アクティブオブジェクトがありません")
            return {'CANCELLED'}

        orig_mode = context.mode
        # カーソルの現在位置を保存
        cursor_location_backup = context.scene.cursor.location.copy()

        target_world = None

        # if context.mode == 'OBJECT':
        #     # --- オブジェクト全体の頂点の重心 ---
        #     mesh = obj.data
        #     verts = [v.co for v in mesh.vertices]
        #     if verts:
        #         center_local = sum(verts, Vector()) / len(verts)
        #         target_world = obj.matrix_world @ center_local
        if context.mode == 'OBJECT':
            if obj.select_get() and obj.type == 'MESH' and len(obj.data.vertices) > 0:
                # メッシュ全体の重心を計算
                mesh = obj.data
                verts = [v.co for v in mesh.vertices]
                center_local = sum(verts, Vector()) / len(verts)
                target_world = obj.matrix_world @ center_local
            else:
                # アクティブだけど非選択、または頂点がない場合は何もしない
                self.report({'WARNING'}, "オブジェクトが選択されていないか頂点がありません")
                return {'CANCELLED'}

        elif context.mode == 'EDIT_MESH':
            bm = bmesh.from_edit_mesh(obj.data)
            sel_mode = context.tool_settings.mesh_select_mode

            if sel_mode[0]:  # 頂点モード
                sel_verts = [v for v in bm.verts if v.select]
                active_vert = bm.select_history.active if isinstance(bm.select_history.active, bmesh.types.BMVert) else None

                if active_vert and len(sel_verts) > 1:
                    coords = [v.co for v in sel_verts]
                    center_local = sum(coords, Vector()) / len(coords)
                elif active_vert:
                    center_local = active_vert.co.copy()
                elif sel_verts:
                    coords = [v.co for v in sel_verts]
                    center_local = sum(coords, Vector()) / len(coords)
                else:
                    self.report({'WARNING'}, "頂点が選択されていません")
                    return {'CANCELLED'}
                target_world = obj.matrix_world @ center_local

            elif sel_mode[1]:  # 辺モード
                active_edge = bm.select_history.active if isinstance(bm.select_history.active, bmesh.types.BMEdge) else None
                if active_edge:
                    v1, v2 = active_edge.verts
                    center_local = (v1.co + v2.co) / 2
                    target_world = obj.matrix_world @ center_local
                else:
                    self.report({'WARNING'}, "アクティブな辺がありません")
                    return {'CANCELLED'}

            elif sel_mode[2]:  # 面モード
                active_face = bm.select_history.active if isinstance(bm.select_history.active, bmesh.types.BMFace) else None
                if active_face:
                    center_local = active_face.calc_center_median()
                    target_world = obj.matrix_world @ center_local
                else:
                    self.report({'WARNING'}, "アクティブな面がありません")
                    return {'CANCELLED'}

        if target_world:
            # 一時的にカーソルを移動
            context.scene.cursor.location = target_world

            # 原点をカーソルに設定
            bpy.ops.object.mode_set(mode='OBJECT')
            bpy.ops.object.origin_set(type='ORIGIN_CURSOR')
            # 元のモードに戻す
            if orig_mode == 'EDIT_MESH':
                bpy.ops.object.mode_set(mode='EDIT')
            elif orig_mode != 'OBJECT':
                bpy.ops.object.mode_set(mode=orig_mode)
            # カーソルを元に戻す
            context.scene.cursor.location = cursor_location_backup

            self.report({'INFO'}, "原点を移動しました（カーソル位置は復元）")
        else:
            self.report({'WARNING'}, "移動先を計算できませんでした")

        return {'FINISHED'}


class VIEW3D_PT_smart_origin_panel(bpy.types.Panel):
    bl_label = "原点ツール"
    bl_idname = "VIEW3D_PT_smart_origin_panel"
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = "My Tool"

    def draw(self, context):
        layout = self.layout
        col = layout.column(align=False)

        col.operator("object.smart_origin", icon="PIVOT_CURSOR")

        # -------------------------------
        col.separator()
        box = col.box()
        box.label(text="【オブジェクトの原点を移動】", icon="OBJECT_ORIGIN")
        box.label(text="・原点を3Dカーソルへ")

        # 手順部分を強調（ネストボックス）
        sub = box.box()
        sub.label(text="オブジェクトモード")
        sub.label(text="  > Set Origin")
        sub.label(text="  > Origin to 3D Cursor")

        # -------------------------------
        col.separator()
        box = col.box()
        box.label(text="【オブジェクトを移動】", icon="OBJECT_DATA")
        box.label(text="・オブジェクトを3Dカーソルへ原点で")
        box.label(text="  合わせる")

        sub = box.box()
        sub.label(text="オブジェクトモード")
        sub.label(text="  > Shift＋S")
        sub.label(text="  > Selection to Cursor")

        # -------------------------------
        col.separator()
        box = col.box()
        box.label(text="【3Dカーソルを移動】", icon="CURSOR")
        box.label(text="・3Dカーソルを原点に移動")

        sub = box.box()
        sub.label(text="オブジェクトモード")
        sub.label(text="  > Shift＋S")
        sub.label(text="  > Cursor to Selected")

        box.label(text="・マウスの位置に3Dカーソルを移動")
        sub = box.box()
        sub.label(text="オブジェクトモード")
        sub.label(text="  > Shift＋右クリック")

        box.label(text="・3Dカーソルの位置をリセット")
        sub = box.box()
        sub.label(text="オブジェクトモード")
        sub.label(text="  > Shift＋C")


def register():
    bpy.utils.register_class(OBJECT_OT_smart_origin)
    bpy.utils.register_class(VIEW3D_PT_smart_origin_panel)


def unregister():
    bpy.utils.unregister_class(OBJECT_OT_smart_origin)
    bpy.utils.unregister_class(VIEW3D_PT_smart_origin_panel)


if __name__ == "__main__":
    register()
