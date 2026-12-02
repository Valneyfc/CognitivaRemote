<?php

namespace App\Enums;

enum TenantRole: string
{
    case Admin = 'admin';
    case Supervisor = 'supervisor';
    case Technician = 'technician';
    case Customer = 'customer';
}

