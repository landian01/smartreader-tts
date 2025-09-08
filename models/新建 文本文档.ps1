# 设置路径
$root = "D:\GSVI_V4\models"
$v4 = Join-Path $root "v4"
$v2 = Join-Path $root "v2"
$ref = Join-Path $root ".\reference_audios\emotions"

# 获取v2下所有角色目录
$roles = Get-ChildItem -Path $v2 -Directory

foreach ($role in $roles) {
    $roleName = $role.Name
    $refRoleDir = Join-Path $ref $roleName
    $v2RoleDir = Join-Path $v2 $roleName

    # 如果参考音频目录存在
    if (Test-Path $refRoleDir) {
        # 确保v2下的角色目录存在
        if (-not (Test-Path $v2RoleDir)) {
            New-Item -ItemType Directory -Path $v2RoleDir | Out-Null
        }
        # 拷贝所有参考音频到v2对应目录
        Copy-Item -Path (Join-Path $refRoleDir "*") -Destination $v2RoleDir -Recurse -Force
        Write-Host "已拷贝 $refRoleDir 到 $v2RoleDir"
    } else {
        Write-Host "未找到 $refRoleDir，跳过"
    }
}