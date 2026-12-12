// ponte-audio: ouve o som que sai no Mac (Discord, Meet, Zoom, navegador...) e escreve na saida padrao
// como float32 mono, na taxa pedida (padrao 16000). Usa o ScreenCaptureKit (macOS 13+), que pede a permissao
// "Gravacao de Tela e Audio do Sistema" uma vez. Nada e gravado em disco: o Ponte le direto do cano.
//
// Uso: ponte-audio [taxa]        mensagens (ok, erro, sem permissao) vao pra saida de erro.
// Codigos de saida: 3 = sem permissao, 4 = nao achou monitor, 1 = outro erro.
import AVFoundation
import CoreGraphics
import CoreMedia
import Foundation
import ScreenCaptureKit

setvbuf(stderr, nil, _IONBF, 0)
signal(SIGPIPE, SIG_IGN)   // o Ponte fechou o cano: sai pelo erro de escrita, sem travar

let taxa = Int(CommandLine.arguments.dropFirst().first ?? "") ?? 16000
let saida = FileHandle.standardOutput

final class Ouvinte: NSObject, SCStreamOutput, SCStreamDelegate {
    func stream(_ stream: SCStream, didOutputSampleBuffer sb: CMSampleBuffer, of type: SCStreamOutputType) {
        guard type == .audio, sb.isValid, CMSampleBufferGetNumSamples(sb) > 0 else { return }
        var tamanho = 0
        CMSampleBufferGetAudioBufferListWithRetainedBlockBuffer(
            sb, bufferListSizeNeededOut: &tamanho, bufferListOut: nil, bufferListSize: 0,
            blockBufferAllocator: nil, blockBufferMemoryAllocator: nil, flags: 0, blockBufferOut: nil)
        guard tamanho > 0 else { return }
        let mem = UnsafeMutableRawPointer.allocate(byteCount: tamanho, alignment: 16)
        defer { mem.deallocate() }
        let abl = mem.bindMemory(to: AudioBufferList.self, capacity: 1)
        var bloco: CMBlockBuffer?
        let st = CMSampleBufferGetAudioBufferListWithRetainedBlockBuffer(
            sb, bufferListSizeNeededOut: nil, bufferListOut: abl, bufferListSize: tamanho,
            blockBufferAllocator: nil, blockBufferMemoryAllocator: nil,
            flags: kCMSampleBufferFlag_AudioBufferList_Assure16ByteAlignment, blockBufferOut: &bloco)
        guard st == noErr else { return }
        let lista = UnsafeMutableAudioBufferListPointer(abl)
        guard let b = lista.first, let p = b.mData, b.mDataByteSize > 0 else { return }
        // mono pedido na configuracao: o primeiro buffer ja e o canal todo (float32)
        let dados = Data(bytes: p, count: Int(b.mDataByteSize))
        do { try saida.write(contentsOf: dados) } catch { exit(0) }
    }

    func stream(_ stream: SCStream, didStopWithError error: Error) {
        fputs("parou: \(error.localizedDescription)\n", stderr)
        exit(1)
    }
}

final class Tela: NSObject, SCStreamOutput {
    // o ScreenCaptureKit sempre manda imagem tambem; aqui ela e jogada fora (1 quadro por segundo, 2x2 px)
    func stream(_ stream: SCStream, didOutputSampleBuffer sb: CMSampleBuffer, of type: SCStreamOutputType) {}
}

var guardar: [AnyObject] = []

func comecar() async {
    if !CGPreflightScreenCaptureAccess() {
        _ = CGRequestScreenCaptureAccess()   // mostra o pedido do Mac na primeira vez
        fputs("sem permissao\n", stderr)
        exit(3)
    }
    do {
        let conteudo = try await SCShareableContent.excludingDesktopWindows(false, onScreenWindowsOnly: true)
        guard let monitor = conteudo.displays.first else {
            fputs("nao achou monitor\n", stderr)
            exit(4)
        }
        let filtro = SCContentFilter(display: monitor, excludingApplications: [], exceptingWindows: [])
        let cfg = SCStreamConfiguration()
        cfg.capturesAudio = true
        cfg.excludesCurrentProcessAudio = true
        cfg.sampleRate = taxa
        cfg.channelCount = 1
        cfg.width = 2
        cfg.height = 2
        cfg.minimumFrameInterval = CMTime(value: 1, timescale: 1)
        cfg.queueDepth = 5
        let ouvinte = Ouvinte()
        let tela = Tela()
        let stream = SCStream(filter: filtro, configuration: cfg, delegate: ouvinte)
        try stream.addStreamOutput(ouvinte, type: .audio, sampleHandlerQueue: DispatchQueue(label: "ponte.audio"))
        try stream.addStreamOutput(tela, type: .screen, sampleHandlerQueue: DispatchQueue(label: "ponte.tela"))
        try await stream.startCapture()
        guardar = [ouvinte, tela, stream]
        fputs("ok \(taxa)\n", stderr)
    } catch {
        let ns = error as NSError
        // -3801 = o usuario nao deu a permissao (SCStreamErrorUserDeclined)
        if ns.code == -3801 { fputs("sem permissao\n", stderr); exit(3) }
        fputs("erro: \(ns.domain) \(ns.code) \(error.localizedDescription)\n", stderr)
        exit(1)
    }
}

// se o Ponte morrer sem fechar o cano, sai sozinho quando o processo pai sumir
let pai = getppid()
Timer.scheduledTimer(withTimeInterval: 2, repeats: true) { _ in if getppid() != pai { exit(0) } }

Task { await comecar() }
RunLoop.main.run()
