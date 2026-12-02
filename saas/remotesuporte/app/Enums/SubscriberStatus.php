<?php

namespace App\Enums;

enum SubscriberStatus: string
{
    case Trial = 'trial';
    case Active = 'active';
    case Overdue = 'overdue';
    case Suspended = 'suspended';
    case Cancelled = 'cancelled';
}

