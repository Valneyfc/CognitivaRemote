<?php

namespace App\Http\Controllers;

use App\Models\Payment;
use App\Services\MoneyService;
use App\Services\PlatformFinancialReportService;
use Illuminate\Http\Request;
use Illuminate\Support\Facades\Gate;
use Inertia\Inertia;
use Inertia\Response;
use Symfony\Component\HttpFoundation\StreamedResponse;

final class PlatformFinancialReportController extends Controller
{
    private function filters(Request $request, PlatformFinancialReportService $service): array
    {
        $input = $request->validate([
            'from' => ['nullable', 'date_format:Y-m-d'],
            'to' => ['nullable', 'date_format:Y-m-d'],
            'subscriber_id' => ['nullable', 'integer', 'min:1'],
        ]);

        return $service->filters($input);
    }

    public function index(Request $request, PlatformFinancialReportService $service): Response
    {
        Gate::authorize('viewAny', Payment::class);
        $filters = $this->filters($request, $service);
        $available = $service->available();

        return Inertia::render('PlatformFinancialReports', [
            'available' => $available,
            'filters' => $filters,
            'summary' => $available ? $service->summary($filters) : null,
            'movements' => $available
                ? $service->entries($filters)->orderByDesc('occurred_at')
                    ->orderByDesc('source_id')->paginate(25)->withQueryString()
                : null,
        ]);
    }

    public function export(Request $request, PlatformFinancialReportService $service): StreamedResponse
    {
        Gate::authorize('viewAny', Payment::class);
        $filters = $this->filters($request, $service);
        abort_unless($service->available(), 503);
        $service->assertLedgerIntegrity($filters);
        abort_if($service->entries($filters)->count() > 100000, 422, 'Exportação acima do limite de 100.000 registros.');

        $filename = 'financeiro-'.$filters['from'].'-'.$filters['to'].'.csv';

        return response()->streamDownload(function () use ($service, $filters): void {
            $output = fopen('php://output', 'wb');
            if ($output === false) {
                throw new \RuntimeException('Não foi possível gerar o CSV.');
            }
            // UTF-8 BOM para leitores de planilha em pt-BR.
            fwrite($output, "\xEF\xBB\xBF");
            fputcsv($output, [
                'Data do registro', 'Tipo', 'Assinante ID', 'Assinante',
                'Fatura ID', 'Provedor', 'Referência', 'Valor BRL', 'Natureza',
            ], ';');
            $types = [
                'receipt' => ['Recebimento bruto', 'Crédito'],
                'manual_refund' => ['Estorno manual', 'Débito'],
                'asaas_refund' => ['Estorno Asaas concluído', 'Débito'],
            ];
            $count = 0;
            foreach ($service->entries($filters)->orderBy('occurred_at')
                ->orderBy('source_id')->cursor() as $entry) {
                if (++$count > 100000) {
                    throw new \RuntimeException('Exportação excede o limite de 100.000 registros.');
                }
                $kind = $types[$entry->kind] ?? null;
                if ($kind === null) {
                    throw new \RuntimeException('Tipo de lançamento não permitido.');
                }
                $clean = static function (mixed $value): string {
                    $text = str_replace(["\r", "\n", "\0"], ' ', (string) $value);
                    // Previne interpretação de fórmulas ao abrir CSV.
                    return preg_match('/^\s*[=+\-@]/u', $text) ? "'".$text : $text;
                };
                fputcsv($output, [
                    $clean($entry->occurred_at), $kind[0],
                    (int) $entry->subscriber_id,
                    $clean($entry->subscriber_name),
                    (int) $entry->invoice_id, $clean($entry->provider),
                    $clean($entry->reference),
                    MoneyService::fromCents(MoneyService::toCents((string) $entry->amount)),
                    $kind[1],
                ], ';');
            }
            fclose($output);
        }, $filename, [
            'Content-Type' => 'text/csv; charset=UTF-8',
            'Cache-Control' => 'private, no-store',
            'X-Content-Type-Options' => 'nosniff',
        ]);
    }
}

