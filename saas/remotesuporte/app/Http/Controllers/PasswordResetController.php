<?php

namespace App\Http\Controllers;

use App\Http\Requests\ForgotPasswordRequest;
use App\Http\Requests\ResetPasswordRequest;
use App\Models\AuditLog;
use App\Models\User;
use Illuminate\Auth\Events\PasswordReset;
use Illuminate\Http\RedirectResponse;
use Illuminate\Http\Request;
use Illuminate\Support\Facades\DB;
use Illuminate\Support\Facades\Password;
use Illuminate\Support\Facades\Schema;
use Illuminate\Support\Str;
use Inertia\Inertia;
use Symfony\Component\HttpFoundation\Response;

class PasswordResetController extends Controller
{
    public function create(Request $request): Response
    {
        return $this->page($request, 'ForgotPassword', ['status' => $request->session()->get('password_status')]);
    }

    public function send(ForgotPasswordRequest $request): RedirectResponse
    {
        if ($this->available()) {
            $email = $request->validated('email');
            try {
                Password::broker('users')->sendResetLink(['email' => $email, 'is_active' => true]);
            } catch (\Throwable $exception) {
                // Do not log exception messages that may contain recipient or token.
                logger()->warning('Falha no envio de recuperação de senha.', ['exception_type' => $exception::class]);
            }
        }

        return back()->with('password_status', 'Se a conta estiver habilitada, as instruções serão enviadas ao e-mail informado.');
    }

    public function edit(Request $request, string $token): Response
    {
        return $this->page($request, 'ResetPassword', [
            'token' => $token, 'email' => is_string($request->query('email')) ? $request->query('email') : '',
        ]);
    }

    public function update(ResetPasswordRequest $request): RedirectResponse
    {
        if (! $this->available()) {
            return back()->withErrors(['email' => 'Não foi possível redefinir a senha. Solicite um novo link.']);
        }

        $credentials = $request->validated();
        $status = DB::transaction(function () use ($credentials) {
            $user = User::query()->where('email', $credentials['email'])->where('is_active', true)->lockForUpdate()->first();
            if (! $user) {
                return Password::INVALID_TOKEN;
            }

            return Password::broker('users')->reset(
                $credentials + ['is_active' => true],
                function (User $account, string $password): void {
                    $changes = [
                        'password' => $password,
                        'remember_token' => Str::random(60),
                    ];
                    if (Schema::hasColumn('users', 'mfa_session_version')) {
                        $changes['mfa_session_version'] = bin2hex(random_bytes(32));
                    }
                    $account->forceFill($changes)->save();

                    DB::table('sessions')->where('user_id', $account->id)->delete();

                    $log = new AuditLog;
                    $log->forceFill([
                        'actor_id' => $account->id, 'entity_type' => 'User', 'entity_id' => $account->id,
                        'action' => 'updated', 'before' => null,
                        'after' => ['password_reset' => true], 'created_at' => now(),
                    ])->save();

                    DB::afterCommit(fn () => event(new PasswordReset($account)));
                }
            );
        }, 3);

        if ($status !== Password::PASSWORD_RESET) {
            return back()->withErrors(['email' => 'Não foi possível redefinir a senha. Solicite um novo link.']);
        }

        $request->session()->regenerate();

        return redirect()->route('login')->with('password_status', 'Senha redefinida. Entre com sua nova senha.');
    }

    private function available(): bool
    {
        return Schema::hasColumn('users', 'is_active')
            && Schema::hasTable('audit_logs')
            && Schema::hasTable(config('auth.passwords.users.table'))
            && Schema::hasTable('sessions');
    }

    private function page(Request $request, string $component, array $props): Response
    {
        $response = Inertia::render($component, $props)->toResponse($request);
        $response->headers->set('Cache-Control', 'no-store, private');
        $response->headers->set('Referrer-Policy', 'no-referrer');

        return $response;
    }
}

