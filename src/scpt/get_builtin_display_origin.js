// 内蔵ディスプレイのQuartzグローバル座標系での原点("x,y")を標準出力する。
// 内蔵ディスプレイが見つからない場合・取得に失敗した場合はメインディスプレイ基準の"0,0"を出力する
// (kindle2jpeg.scptからこの値をウィンドウ配置のオフセットとして使い、
//  どちらのディスプレイが「メインディスプレイ」に設定されていても内蔵ディスプレイ側を撮影対象にする)。
function run() {
	try {
		ObjC.import('AppKit');
		ObjC.import('CoreGraphics');

		var screens = $.NSScreen.screens;
		var mainHeight = screens.objectAtIndex(0).frame.size.height;

		for (var i = 0; i < screens.count; i++) {
			var screen = screens.objectAtIndex(i);
			var displayId = screen.deviceDescription.objectForKey('NSScreenNumber').unsignedIntValue;
			if ($.CGDisplayIsBuiltin(displayId)) {
				var frame = screen.frame;
				// NSScreen.frameはCocoa座標系(原点:メインディスプレイ左下、Y上向き)のため、
				// System Events/screencapture -Rが使うQuartz座標系(原点:メインディスプレイ左上、Y下向き)に変換する
				var quartzX = frame.origin.x;
				var quartzY = mainHeight - frame.origin.y - frame.size.height;
				return quartzX + ',' + quartzY;
			}
		}
	} catch (e) {
		// 取得失敗時はメインディスプレイ基準にフォールバック
	}
	return '0,0';
}
