# Go export status inventory

Generated from Go functionalish at `71d13e4567caa8d5edbb2cd3ec5382b40a54f0f7`.
One row per exported declaration, not just per unique method name.
Fields and types are included. Mapping links point to the explanatory groups in PARITY.md.

Implemented rows cover the explicitly described Blood form, not full Go source compatibility.
Lazy std.Iter objects are pure single-pass cursors. Their captured/effectful factory form is blocked.
Eager adaptations do not retain deferred execution or upstream short-circuiting.
Blocked rows may name a tested limited alternative, but do not claim the original API works.

Inventory: 517 declarations, including 479 functions/methods.
Counts are an inventory, not a completion percentage: Blocked=85, Implemented=254, Native equivalent=178.

Regenerate with `python3 functionalish/repros/api_matrix.py /path/to/go-libs/functionalish`.

| Go export | Source | Status | Mapping group |
| --- | --- | --- | --- |
| `kv.Seq2` | `kv/kv.go:26` | Blocked | [kv:Seq2](PARITY.md#kv) |
| `kv.Of` | `kv/kv.go:33` | Implemented (pure lazy form) | [kv:Of](PARITY.md#kv) |
| `kv.FromSeq` | `kv/kv.go:44` | Native equivalent | [kv:FromSeq](PARITY.md#kv) |
| `kv.Seq2.Filter` | `kv/kv.go:59` | Implemented (pure lazy form) | [kv:Filter](PARITY.md#kv) |
| `kv.Seq2.MapValues` | `kv/kv.go:76` | Implemented (pure lazy form) | [kv:MapValues](PARITY.md#kv) |
| `kv.Seq2.MapKeys` | `kv/kv.go:87` | Implemented (pure lazy form) | [kv:MapValues](PARITY.md#kv) |
| `kv.Seq2.Map` | `kv/kv.go:100` | Implemented (pure lazy form) | [kv:Filter](PARITY.md#kv) |
| `kv.Seq2.Fold` | `kv/kv.go:111` | Native equivalent | [kv:Fold](PARITY.md#kv) |
| `kv.Seq2.Keys` | `kv/kv.go:124` | Implemented (pure lazy form) | [kv:MapValues](PARITY.md#kv) |
| `kv.Seq2.Values` | `kv/kv.go:135` | Implemented (pure lazy form) | [kv:MapValues](PARITY.md#kv) |
| `kv.Seq2.ToSeq` | `kv/kv.go:146` | Native equivalent | [kv:FromSeq](PARITY.md#kv) |
| `kv.Seq2.ToMap` | `kv/kv.go:157` | Implemented | [kv:ToMap](PARITY.md#kv) |
| `kv.Seq2.ContainsKey` | `kv/kv.go:166` | Native equivalent | [kv:Fold](PARITY.md#kv) |
| `list.List` | `list/list.go:32` | Implemented | [list:List](PARITY.md#list) |
| `list.Of` | `list/list.go:39` | Implemented | [list:List](PARITY.md#list) |
| `list.FromSlice` | `list/list.go:46` | Implemented | [list:List](PARITY.md#list) |
| `list.Replicate` | `list/list.go:54` | Implemented | [list:List](PARITY.md#list) |
| `list.Init` | `list/list.go:67` | Implemented | [list:List](PARITY.md#list) |
| `list.List.Filter` | `list/list.go:81` | Implemented | [list:Filter](PARITY.md#list) |
| `list.List.Exclude` | `list/list.go:92` | Implemented | [list:Filter](PARITY.md#list) |
| `list.List.Append` | `list/list.go:97` | Implemented | [list:Filter](PARITY.md#list) |
| `list.List.Concat` | `list/list.go:105` | Implemented | [list:Filter](PARITY.md#list) |
| `list.List.Truncate` | `list/list.go:120` | Implemented | [list:Filter](PARITY.md#list) |
| `list.List.Skip` | `list/list.go:134` | Implemented | [list:Filter](PARITY.md#list) |
| `list.List.TakeWhile` | `list/list.go:147` | Implemented | [list:Filter](PARITY.md#list) |
| `list.List.SkipWhile` | `list/list.go:159` | Implemented | [list:Filter](PARITY.md#list) |
| `list.List.Rev` | `list/list.go:171` | Implemented | [list:Filter](PARITY.md#list) |
| `list.List.SortWith` | `list/list.go:180` | Implemented | [list:SortWith](PARITY.md#list) |
| `list.List.Tail` | `list/list.go:187` | Implemented | [list:Filter](PARITY.md#list) |
| `list.List.InsertAt` | `list/list.go:191` | Implemented | [list:SortWith](PARITY.md#list) |
| `list.List.RemoveAt` | `list/list.go:204` | Implemented | [list:SortWith](PARITY.md#list) |
| `list.List.UpdateAt` | `list/list.go:216` | Implemented | [list:SortWith](PARITY.md#list) |
| `list.List.Iter` | `list/list.go:228` | Implemented | [list:Iter](PARITY.md#list) |
| `list.List.Iteri` | `list/list.go:235` | Implemented | [list:Iter](PARITY.md#list) |
| `list.List.All` | `list/list.go:242` | Native equivalent | [list:All](PARITY.md#list) |
| `list.List.IsEmpty` | `list/list.go:253` | Implemented | [list:ToSlice](PARITY.md#list) |
| `list.List.Length` | `list/list.go:256` | Implemented | [list:ToSlice](PARITY.md#list) |
| `list.List.At` | `list/list.go:259` | Implemented | [list:At](PARITY.md#list) |
| `list.List.Head` | `list/list.go:267` | Implemented | [list:At](PARITY.md#list) |
| `list.List.TryHead` | `list/list.go:276` | Implemented | [list:At](PARITY.md#list) |
| `list.List.Last` | `list/list.go:284` | Implemented | [list:At](PARITY.md#list) |
| `list.List.TryLast` | `list/list.go:293` | Implemented | [list:At](PARITY.md#list) |
| `list.List.CountBy` | `list/list.go:301` | Implemented | [list:Iter](PARITY.md#list) |
| `list.List.Exists` | `list/list.go:312` | Implemented | [list:Iter](PARITY.md#list) |
| `list.List.ForAll` | `list/list.go:322` | Implemented | [list:Iter](PARITY.md#list) |
| `list.List.TryFind` | `list/list.go:332` | Implemented | [list:Iter](PARITY.md#list) |
| `list.List.TryFindBack` | `list/list.go:342` | Implemented | [list:Iter](PARITY.md#list) |
| `list.List.Reduce` | `list/list.go:352` | Implemented | [list:Iter](PARITY.md#list) |
| `list.List.ToSlice` | `list/list.go:365` | Implemented | [list:ToSlice](PARITY.md#list) |
| `list.List.Map` | `list/list.go:374` | Implemented | [list:Map](PARITY.md#list) |
| `list.List.Mapi` | `list/list.go:383` | Implemented | [list:Map](PARITY.md#list) |
| `list.List.Collect` | `list/list.go:392` | Implemented | [list:Map](PARITY.md#list) |
| `list.List.Choose` | `list/list.go:401` | Implemented | [list:Map](PARITY.md#list) |
| `list.List.Fold` | `list/list.go:412` | Implemented | [list:Map](PARITY.md#list) |
| `list.List.FoldBack` | `list/list.go:421` | Implemented | [list:Map](PARITY.md#list) |
| `list.List.GroupBy` | `list/list.go:430` | Implemented | [list:Map](PARITY.md#list) |
| `list.List.SortBy` | `list/list.go:440` | Implemented | [list:SortWith](PARITY.md#list) |
| `list.List.SortByDescending` | `list/list.go:447` | Implemented | [list:SortWith](PARITY.md#list) |
| `list.List.DistinctBy` | `list/list.go:454` | Implemented | [list:Map](PARITY.md#list) |
| `list.List.TryPick` | `list/list.go:468` | Implemented | [list:Map](PARITY.md#list) |
| `list.List.Scan` | `list/list.go:479` | Implemented | [list:Map](PARITY.md#list) |
| `list.List.ScanBack` | `list/list.go:490` | Implemented | [list:Map](PARITY.md#list) |
| `list.List.MapFold` | `list/list.go:501` | Implemented | [list:Map](PARITY.md#list) |
| `list.List.ZipWith` | `list/list.go:511` | Implemented | [list:Map](PARITY.md#list) |
| `list.List.ZipWith3` | `list/list.go:521` | Implemented | [list:Map](PARITY.md#list) |
| `list.Zip` | `list/list.go:536` | Implemented | [list:Zip](PARITY.md#list) |
| `list.Distinct` | `list/list.go:546` | Implemented | [list:Zip](PARITY.md#list) |
| `list.Contains` | `list/list.go:559` | Implemented | [list:ToSlice](PARITY.md#list) |
| `list.Except` | `list/list.go:569` | Implemented | [list:Zip](PARITY.md#list) |
| `option.Option` | `option/option.go:9` | Native equivalent | [option:Option](PARITY.md#option) |
| `option.Some` | `option/option.go:15` | Native equivalent | [option:Option](PARITY.md#option) |
| `option.None` | `option/option.go:18` | Native equivalent | [option:Option](PARITY.md#option) |
| `option.Empty` | `option/option.go:21` | Native equivalent | [option:Option](PARITY.md#option) |
| `option.Option.IsSome` | `option/option.go:24` | Native equivalent | [option:IsSome](PARITY.md#option) |
| `option.Option.IsNone` | `option/option.go:27` | Native equivalent | [option:IsSome](PARITY.md#option) |
| `option.Option.Unwrap` | `option/option.go:30` | Native equivalent | [option:Unwrap](PARITY.md#option) |
| `option.Option.UnwrapOr` | `option/option.go:38` | Native equivalent | [option:UnwrapOr](PARITY.md#option) |
| `option.Option.UnwrapOrElse` | `option/option.go:46` | Native equivalent | [option:UnwrapOr](PARITY.md#option) |
| `option.Option.Filter` | `option/option.go:54` | Native equivalent | [option:Map](PARITY.md#option) |
| `option.Option.ToSlice` | `option/option.go:62` | Implemented | [option:ToSlice](PARITY.md#option) |
| `option.Option.Map` | `option/option.go:72` | Native equivalent | [option:Map](PARITY.md#option) |
| `option.Option.Bind` | `option/option.go:80` | Native equivalent | [option:Map](PARITY.md#option) |
| `option.Option.OrElse` | `option/option.go:88` | Native equivalent | [option:OrElse](PARITY.md#option) |
| `option.Option.DefaultWith` | `option/option.go:97` | Native equivalent | [option:UnwrapOr](PARITY.md#option) |
| `option.Option.Tee` | `option/option.go:106` | Native equivalent | [option:Tee](PARITY.md#option) |
| `option.Option.TeeNone` | `option/option.go:115` | Native equivalent | [option:Tee](PARITY.md#option) |
| `option.Option.ZipWith` | `option/option.go:123` | Native equivalent | [option:ZipWith](PARITY.md#option) |
| `option.Zip` | `option/option.go:135` | Implemented | [option:Zip](PARITY.md#option) |
| `option.Flatten` | `option/option.go:145` | Native equivalent | [option:Flatten](PARITY.md#option) |
| `option.Contains` | `option/option.go:155` | Native equivalent | [option:Contains](PARITY.md#option) |
| `option.Pair` | `option/option.go:160` | Native equivalent | [option:Pair](PARITY.md#option) |
| `option.PairOf` | `option/option.go:163` | Native equivalent | [option:Pair](PARITY.md#option) |
| `pipe.Inc` | `pipe/helpers.go:6` | Native equivalent | [pipe:Identity](PARITY.md#pipe) |
| `pipe.Dec` | `pipe/helpers.go:9` | Native equivalent | [pipe:Identity](PARITY.md#pipe) |
| `pipe.Add` | `pipe/helpers.go:14` | Blocked | [pipe:Add](PARITY.md#pipe) |
| `pipe.Sub` | `pipe/helpers.go:17` | Blocked | [pipe:Add](PARITY.md#pipe) |
| `pipe.Mul` | `pipe/helpers.go:20` | Blocked | [pipe:Add](PARITY.md#pipe) |
| `pipe.Div` | `pipe/helpers.go:24` | Blocked | [pipe:Add](PARITY.md#pipe) |
| `pipe.Negate` | `pipe/helpers.go:27` | Native equivalent | [pipe:Identity](PARITY.md#pipe) |
| `pipe.Abs` | `pipe/helpers.go:32` | Native equivalent | [pipe:Identity](PARITY.md#pipe) |
| `pipe.Clamp` | `pipe/helpers.go:46` | Blocked | [pipe:Add](PARITY.md#pipe) |
| `pipe.And` | `pipe/helpers.go:67` | Blocked | [pipe:And](PARITY.md#pipe) |
| `pipe.Or` | `pipe/helpers.go:82` | Blocked | [pipe:And](PARITY.md#pipe) |
| `pipe.Const` | `pipe/helpers.go:99` | Blocked | [pipe:And](PARITY.md#pipe) |
| `pipe.Flip` | `pipe/helpers.go:107` | Blocked | [pipe:And](PARITY.md#pipe) |
| `pipe.On` | `pipe/helpers.go:116` | Blocked | [pipe:And](PARITY.md#pipe) |
| `pipe.Curry2` | `pipe/helpers.go:126` | Blocked | [pipe:Curry2](PARITY.md#pipe) |
| `pipe.Uncurry2` | `pipe/helpers.go:136` | Blocked | [pipe:Curry2](PARITY.md#pipe) |
| `pipe.Partial1` | `pipe/helpers.go:145` | Blocked | [pipe:And](PARITY.md#pipe) |
| `pipe.Partial2` | `pipe/helpers.go:154` | Blocked | [pipe:And](PARITY.md#pipe) |
| `pipe.Pipe2` | `pipe/pipe.go:16` | Implemented | [pipe:Pipe2](PARITY.md#pipe) |
| `pipe.Pipe3` | `pipe/pipe.go:21` | Implemented | [pipe:Pipe2](PARITY.md#pipe) |
| `pipe.Pipe4` | `pipe/pipe.go:26` | Implemented | [pipe:Pipe2](PARITY.md#pipe) |
| `pipe.Pipe5` | `pipe/pipe.go:31` | Implemented | [pipe:Pipe2](PARITY.md#pipe) |
| `pipe.Pipe6` | `pipe/pipe.go:36` | Implemented | [pipe:Pipe2](PARITY.md#pipe) |
| `pipe.Pipe7` | `pipe/pipe.go:41` | Implemented | [pipe:Pipe2](PARITY.md#pipe) |
| `pipe.Pipe8` | `pipe/pipe.go:46` | Implemented | [pipe:Pipe2](PARITY.md#pipe) |
| `pipe.PipeEndoN` | `pipe/pipe.go:61` | Blocked | [pipe:PipeEndoN](PARITY.md#pipe) |
| `pipe.ComposeEndoN` | `pipe/pipe.go:78` | Blocked | [pipe:PipeEndoN](PARITY.md#pipe) |
| `pipe.Compose2` | `pipe/pipe.go:89` | Blocked | [pipe:Compose2](PARITY.md#pipe) |
| `pipe.Compose3` | `pipe/pipe.go:94` | Blocked | [pipe:Compose3](PARITY.md#pipe) |
| `pipe.Compose4` | `pipe/pipe.go:99` | Blocked | [pipe:Compose3](PARITY.md#pipe) |
| `pipe.Tap` | `pipe/pipe.go:113` | Blocked | [pipe:Tap](PARITY.md#pipe) |
| `pipe.Identity` | `pipe/pipe.go:122` | Native equivalent | [pipe:Identity](PARITY.md#pipe) |
| `pipe.SignedInteger` | `pipe/pipe.go:127` | Blocked | [pipe:SignedInteger](PARITY.md#pipe) |
| `pipe.UnsignedInteger` | `pipe/pipe.go:132` | Blocked | [pipe:SignedInteger](PARITY.md#pipe) |
| `pipe.Integer` | `pipe/pipe.go:138` | Blocked | [pipe:SignedInteger](PARITY.md#pipe) |
| `pipe.Float` | `pipe/pipe.go:143` | Blocked | [pipe:SignedInteger](PARITY.md#pipe) |
| `pipe.Signed` | `pipe/pipe.go:149` | Blocked | [pipe:SignedInteger](PARITY.md#pipe) |
| `pipe.Number` | `pipe/pipe.go:155` | Blocked | [pipe:SignedInteger](PARITY.md#pipe) |
| `pipe.IsTrue` | `pipe/pipe.go:162` | Native equivalent | [pipe:Identity](PARITY.md#pipe) |
| `pipe.IsFalse` | `pipe/pipe.go:165` | Native equivalent | [pipe:Identity](PARITY.md#pipe) |
| `pipe.IsZero` | `pipe/pipe.go:168` | Native equivalent | [pipe:Identity](PARITY.md#pipe) |
| `pipe.IsNonZero` | `pipe/pipe.go:174` | Native equivalent | [pipe:Identity](PARITY.md#pipe) |
| `pipe.IsEven` | `pipe/pipe.go:180` | Native equivalent | [pipe:Identity](PARITY.md#pipe) |
| `pipe.IsOdd` | `pipe/pipe.go:183` | Native equivalent | [pipe:Identity](PARITY.md#pipe) |
| `pipe.IsPositive` | `pipe/pipe.go:186` | Native equivalent | [pipe:Identity](PARITY.md#pipe) |
| `pipe.IsNegative` | `pipe/pipe.go:190` | Native equivalent | [pipe:Identity](PARITY.md#pipe) |
| `pipe.Not` | `pipe/pipe.go:193` | Blocked | [pipe:Add](PARITY.md#pipe) |
| `pseq.MapFn` | `pseq/fluent.go:13` | Blocked | [pseq:MapFn](PARITY.md#pseq) |
| `pseq.FilterFn` | `pseq/fluent.go:18` | Blocked | [pseq:MapFn](PARITY.md#pseq) |
| `pseq.CollectFn` | `pseq/fluent.go:23` | Blocked | [pseq:MapFn](PARITY.md#pseq) |
| `pseq.ChooseFn` | `pseq/fluent.go:28` | Blocked | [pseq:MapFn](PARITY.md#pseq) |
| `pseq.ForEachFn` | `pseq/fluent.go:37` | Blocked | [pseq:MapFn](PARITY.md#pseq) |
| `pseq.GroupByFn` | `pseq/fluent.go:42` | Blocked | [pseq:MapFn](PARITY.md#pseq) |
| `pseq.CountByKeyFn` | `pseq/fluent.go:47` | Blocked | [pseq:MapFn](PARITY.md#pseq) |
| `pseq.PSeq` | `pseq/fluent.go:66` | Implemented | [pseq:PSeq](PARITY.md#pseq) |
| `pseq.Of` | `pseq/fluent.go:72` | Implemented | [pseq:PSeq](PARITY.md#pseq) |
| `pseq.OfSlice` | `pseq/fluent.go:77` | Implemented | [pseq:PSeq](PARITY.md#pseq) |
| `pseq.PSeq.Seq` | `pseq/fluent.go:95` | Implemented | [pseq:PSeq](PARITY.md#pseq) |
| `pseq.PSeq.ToSlice` | `pseq/fluent.go:98` | Implemented | [pseq:PSeq](PARITY.md#pseq) |
| `pseq.PSeq.Filter` | `pseq/fluent.go:106` | Implemented | [pseq:PSeq.Map](PARITY.md#pseq) |
| `pseq.PSeq.Map` | `pseq/fluent.go:115` | Implemented | [pseq:PSeq.Map](PARITY.md#pseq) |
| `pseq.PSeq.Collect` | `pseq/fluent.go:120` | Implemented | [pseq:PSeq.Map](PARITY.md#pseq) |
| `pseq.PSeq.Choose` | `pseq/fluent.go:126` | Implemented | [pseq:PSeq.Map](PARITY.md#pseq) |
| `pseq.PSeq.GroupBy` | `pseq/fluent.go:132` | Implemented | [pseq:PSeq.Map](PARITY.md#pseq) |
| `pseq.PSeq.CountByKey` | `pseq/fluent.go:137` | Implemented | [pseq:PSeq.Map](PARITY.md#pseq) |
| `pseq.PSeq.SumBy` | `pseq/fluent.go:142` | Native equivalent | [pseq:PSeq.SumBy](PARITY.md#pseq) |
| `pseq.PSeq.ForEach` | `pseq/fluent.go:152` | Implemented | [pseq:PSeq.Map](PARITY.md#pseq) |
| `pseq.PSeq.Reduce` | `pseq/fluent.go:158` | Implemented | [pseq:PSeq.Map](PARITY.md#pseq) |
| `pseq.PSeq.Partition` | `pseq/fluent.go:164` | Implemented | [pseq:PSeq.Map](PARITY.md#pseq) |
| `pseq.PSeq.Exists` | `pseq/fluent.go:170` | Implemented | [pseq:PSeq.Map](PARITY.md#pseq) |
| `pseq.PSeq.ForAll` | `pseq/fluent.go:176` | Implemented | [pseq:PSeq.Map](PARITY.md#pseq) |
| `pseq.SumOf` | `pseq/fluent.go:187` | Native equivalent | [pseq:Sum](PARITY.md#pseq) |
| `pseq.Option` | `pseq/pseq.go:53` | Implemented | [pseq:Option](PARITY.md#pseq) |
| `pseq.WithWorkers` | `pseq/pseq.go:57` | Implemented | [pseq:Option](PARITY.md#pseq) |
| `pseq.Map` | `pseq/pseq.go:114` | Implemented | [pseq:Map](PARITY.md#pseq) |
| `pseq.Filter` | `pseq/pseq.go:142` | Implemented | [pseq:Filter](PARITY.md#pseq) |
| `pseq.Collect` | `pseq/pseq.go:179` | Implemented | [pseq:Filter](PARITY.md#pseq) |
| `pseq.Choose` | `pseq/pseq.go:213` | Implemented | [pseq:Filter](PARITY.md#pseq) |
| `pseq.ForEach` | `pseq/pseq.go:253` | Implemented | [pseq:Map](PARITY.md#pseq) |
| `pseq.Reduce` | `pseq/pseq.go:283` | Implemented | [pseq:Reduce](PARITY.md#pseq) |
| `pseq.GroupBy` | `pseq/pseq.go:322` | Implemented | [pseq:GroupBy](PARITY.md#pseq) |
| `pseq.CountByKey` | `pseq/pseq.go:360` | Implemented | [pseq:GroupBy](PARITY.md#pseq) |
| `pseq.Partition` | `pseq/pseq.go:396` | Implemented | [pseq:Filter](PARITY.md#pseq) |
| `pseq.Sum` | `pseq/pseq.go:437` | Native equivalent | [pseq:Sum](PARITY.md#pseq) |
| `pseq.SumBy` | `pseq/pseq.go:471` | Native equivalent | [pseq:SumBy](PARITY.md#pseq) |
| `pseq.Exists` | `pseq/pseq.go:506` | Implemented | [pseq:Exists](PARITY.md#pseq) |
| `pseq.ForAll` | `pseq/pseq.go:540` | Implemented | [pseq:Exists](PARITY.md#pseq) |
| `result.Result` | `result/result.go:13` | Native equivalent | [result:Result](PARITY.md#result) |
| `result.Ok` | `result/result.go:20` | Native equivalent | [result:Result](PARITY.md#result) |
| `result.Err` | `result/result.go:23` | Native equivalent | [result:Result](PARITY.md#result) |
| `result.Try` | `result/result.go:27` | Native equivalent | [result:Try](PARITY.md#result) |
| `result.Result.IsOk` | `result/result.go:36` | Native equivalent | [result:IsOk](PARITY.md#result) |
| `result.Result.IsErr` | `result/result.go:39` | Native equivalent | [result:IsOk](PARITY.md#result) |
| `result.Result.Unwrap` | `result/result.go:42` | Native equivalent | [result:Unwrap](PARITY.md#result) |
| `result.Result.UnwrapOr` | `result/result.go:50` | Native equivalent | [result:UnwrapOr](PARITY.md#result) |
| `result.Result.UnwrapOrElse` | `result/result.go:58` | Native equivalent | [result:UnwrapOr](PARITY.md#result) |
| `result.Result.UnwrapErr` | `result/result.go:66` | Native equivalent | [result:Unwrap](PARITY.md#result) |
| `result.Result.ToOption` | `result/result.go:74` | Native equivalent | [result:ToOption](PARITY.md#result) |
| `result.Result.Map` | `result/result.go:84` | Native equivalent | [result:Map](PARITY.md#result) |
| `result.Result.MapErr` | `result/result.go:92` | Native equivalent | [result:Map](PARITY.md#result) |
| `result.Result.Bind` | `result/result.go:100` | Native equivalent | [result:Map](PARITY.md#result) |
| `result.Result.OrElse` | `result/result.go:108` | Native equivalent | [result:OrElse](PARITY.md#result) |
| `result.Result.Tee` | `result/result.go:117` | Native equivalent | [result:Tee](PARITY.md#result) |
| `result.Result.TeeErr` | `result/result.go:125` | Native equivalent | [result:Tee](PARITY.md#result) |
| `result.Result.ZipWith` | `result/result.go:133` | Native equivalent | [result:ZipWith](PARITY.md#result) |
| `result.FromOption` | `result/result.go:146` | Native equivalent | [result:ToOption](PARITY.md#result) |
| `result.Zip` | `result/result.go:157` | Implemented | [result:Zip](PARITY.md#result) |
| `result.Flatten` | `result/result.go:170` | Native equivalent | [result:Flatten](PARITY.md#result) |
| `result.Contains` | `result/result.go:180` | Native equivalent | [result:Tee](PARITY.md#result) |
| `result.Sequence` | `result/result.go:186` | Implemented | [result:Sequence](PARITY.md#result) |
| `result.Traverse` | `result/result.go:199` | Implemented | [result:Sequence](PARITY.md#result) |
| `seq.ChunkedSeq` | `seq/chunked.go:16` | Blocked | [seq:ChunkedSeq](PARITY.md#seq) |
| `seq.ChunkedToSeq` | `seq/chunked.go:21` | Native equivalent | [seq:ChunkedToSeq](PARITY.md#seq) |
| `seq.ChunkedSeq.ToSlice` | `seq/chunked.go:24` | Implemented | [seq:ChunkedSeq.ToSlice](PARITY.md#seq) |
| `seq.ChunkedSeq.ForEach` | `seq/chunked.go:27` | Native equivalent | [seq:ChunkedSeq.ForEach](PARITY.md#seq) |
| `seq.Then` | `seq/fluent.go:22` | Native equivalent | [seq:Then](PARITY.md#seq) |
| `seq.FilterFn` | `seq/fluent.go:29` | Blocked | [seq:FilterFn](PARITY.md#seq) |
| `seq.ExcludeFn` | `seq/fluent.go:34` | Blocked | [seq:FilterFn](PARITY.md#seq) |
| `seq.TruncateFn` | `seq/fluent.go:39` | Blocked | [seq:FilterFn](PARITY.md#seq) |
| `seq.TakeWhileFn` | `seq/fluent.go:44` | Blocked | [seq:FilterFn](PARITY.md#seq) |
| `seq.SkipFn` | `seq/fluent.go:49` | Blocked | [seq:FilterFn](PARITY.md#seq) |
| `seq.SkipWhileFn` | `seq/fluent.go:54` | Blocked | [seq:FilterFn](PARITY.md#seq) |
| `seq.AppendFn` | `seq/fluent.go:59` | Blocked | [seq:FilterFn](PARITY.md#seq) |
| `seq.SortWithFn` | `seq/fluent.go:64` | Blocked | [seq:FilterFn](PARITY.md#seq) |
| `seq.RevFn` | `seq/fluent.go:69` | Blocked | [seq:FilterFn](PARITY.md#seq) |
| `seq.CycleFn` | `seq/fluent.go:74` | Blocked | [seq:FilterFn](PARITY.md#seq) |
| `seq.TailFn` | `seq/fluent.go:79` | Blocked | [seq:FilterFn](PARITY.md#seq) |
| `seq.MapFn` | `seq/fluent.go:89` | Blocked | [seq:FilterFn](PARITY.md#seq) |
| `seq.MapiFn` | `seq/fluent.go:95` | Blocked | [seq:FilterFn](PARITY.md#seq) |
| `seq.CollectFn` | `seq/fluent.go:101` | Blocked | [seq:FilterFn](PARITY.md#seq) |
| `seq.ChooseFn` | `seq/fluent.go:107` | Blocked | [seq:FilterFn](PARITY.md#seq) |
| `seq.SortByFn` | `seq/fluent.go:113` | Blocked | [seq:FilterFn](PARITY.md#seq) |
| `seq.SortByDescendingFn` | `seq/fluent.go:119` | Blocked | [seq:FilterFn](PARITY.md#seq) |
| `seq.DistinctFn` | `seq/fluent.go:124` | Blocked | [seq:FilterFn](PARITY.md#seq) |
| `seq.DistinctByFn` | `seq/fluent.go:130` | Blocked | [seq:FilterFn](PARITY.md#seq) |
| `seq.IndexedFn` | `seq/fluent.go:135` | Blocked | [seq:FilterFn](PARITY.md#seq) |
| `seq.PairwiseFn` | `seq/fluent.go:140` | Blocked | [seq:FilterFn](PARITY.md#seq) |
| `seq.WindowedFn` | `seq/fluent.go:145` | Blocked | [seq:FilterFn](PARITY.md#seq) |
| `seq.ChunkBySizeFn` | `seq/fluent.go:150` | Blocked | [seq:FilterFn](PARITY.md#seq) |
| `seq.ScanFn` | `seq/fluent.go:156` | Blocked | [seq:FilterFn](PARITY.md#seq) |
| `seq.FoldFn` | `seq/fluent.go:162` | Blocked | [seq:FilterFn](PARITY.md#seq) |
| `seq.GroupByFn` | `seq/fluent.go:168` | Blocked | [seq:FilterFn](PARITY.md#seq) |
| `seq.ExceptFn` | `seq/fluent.go:173` | Blocked | [seq:FilterFn](PARITY.md#seq) |
| `seq.ToSliceFn` | `seq/fluent.go:180` | Blocked | [seq:FilterFn](PARITY.md#seq) |
| `seq.LengthFn` | `seq/fluent.go:185` | Blocked | [seq:FilterFn](PARITY.md#seq) |
| `seq.SumByFn` | `seq/fluent.go:190` | Blocked | [seq:FilterFn](PARITY.md#seq) |
| `seq.MinByFn` | `seq/fluent.go:195` | Blocked | [seq:FilterFn](PARITY.md#seq) |
| `seq.MaxByFn` | `seq/fluent.go:200` | Blocked | [seq:FilterFn](PARITY.md#seq) |
| `seq.AverageByFn` | `seq/fluent.go:205` | Blocked | [seq:FilterFn](PARITY.md#seq) |
| `seq.ZipWithFn` | `seq/fluent.go:211` | Blocked | [seq:FilterFn](PARITY.md#seq) |
| `seq.ZipWith3Fn` | `seq/fluent.go:217` | Blocked | [seq:FilterFn](PARITY.md#seq) |
| `seq.Seq` | `seq/seq.go:28` | Blocked | [seq:Seq](PARITY.md#seq) |
| `seq.OfSlice` | `seq/seq.go:33` | Implemented (pure lazy form) | [seq:OfSlice](PARITY.md#seq) |
| `seq.FromIter` | `seq/seq.go:38` | Implemented | [seq:FromIter](PARITY.md#seq) |
| `seq.Range` | `seq/seq.go:43` | Implemented (pure lazy form) | [seq:Range](PARITY.md#seq) |
| `seq.Replicate` | `seq/seq.go:54` | Implemented (pure lazy form) | [seq:Replicate](PARITY.md#seq) |
| `seq.Empty` | `seq/seq.go:65` | Native equivalent | [seq:Empty](PARITY.md#seq) |
| `seq.Seq.Filter` | `seq/seq.go:72` | Implemented (pure lazy form) | [seq:Filter](PARITY.md#seq) |
| `seq.Seq.Exclude` | `seq/seq.go:83` | Implemented (pure lazy form) | [seq:Exclude](PARITY.md#seq) |
| `seq.Seq.Truncate` | `seq/seq.go:89` | Implemented (pure lazy form) | [seq:Truncate](PARITY.md#seq) |
| `seq.Seq.TakeWhile` | `seq/seq.go:108` | Implemented (pure lazy form) | [seq:Truncate](PARITY.md#seq) |
| `seq.Seq.Skip` | `seq/seq.go:120` | Implemented (pure lazy form) | [seq:Truncate](PARITY.md#seq) |
| `seq.Seq.SkipWhile` | `seq/seq.go:139` | Implemented (pure lazy form) | [seq:Truncate](PARITY.md#seq) |
| `seq.Seq.Append` | `seq/seq.go:155` | Implemented (pure lazy form) | [seq:Append](PARITY.md#seq) |
| `seq.Seq.Cycle` | `seq/seq.go:173` | Implemented (pure lazy form) | [seq:Cycle](PARITY.md#seq) |
| `seq.Seq.SortWith` | `seq/seq.go:186` | Implemented (pure lazy form) | [seq:SortWith](PARITY.md#seq) |
| `seq.Seq.Map` | `seq/seq.go:195` | Implemented (pure lazy form) | [seq:Filter](PARITY.md#seq) |
| `seq.Seq.Collect` | `seq/seq.go:206` | Implemented (pure lazy form) | [seq:Filter](PARITY.md#seq) |
| `seq.Seq.Choose` | `seq/seq.go:219` | Implemented (pure lazy form) | [seq:Filter](PARITY.md#seq) |
| `seq.Seq.Fold` | `seq/seq.go:232` | Implemented | [seq:Fold](PARITY.md#seq) |
| `seq.Seq.GroupBy` | `seq/seq.go:241` | Implemented | [seq:GroupBy](PARITY.md#seq) |
| `seq.Seq.SortBy` | `seq/seq.go:251` | Implemented (pure lazy form) | [seq:SortWith](PARITY.md#seq) |
| `seq.Seq.SortByDescending` | `seq/seq.go:256` | Implemented (pure lazy form) | [seq:SortWith](PARITY.md#seq) |
| `seq.Seq.DistinctBy` | `seq/seq.go:261` | Implemented (pure lazy form) | [seq:Distinct](PARITY.md#seq) |
| `seq.Seq.Rev` | `seq/seq.go:279` | Implemented (pure lazy form) | [seq:SortWith](PARITY.md#seq) |
| `seq.Seq.Iter` | `seq/seq.go:286` | Native equivalent | [seq:Iter](PARITY.md#seq) |
| `seq.Seq.ToSlice` | `seq/seq.go:295` | Implemented | [seq:ToSlice](PARITY.md#seq) |
| `seq.Seq.Length` | `seq/seq.go:298` | Implemented | [seq:Length](PARITY.md#seq) |
| `seq.Seq.CountBy` | `seq/seq.go:307` | Implemented | [seq:CountBy](PARITY.md#seq) |
| `seq.Seq.Exists` | `seq/seq.go:312` | Implemented | [seq:CountBy](PARITY.md#seq) |
| `seq.Seq.ForAll` | `seq/seq.go:322` | Implemented | [seq:CountBy](PARITY.md#seq) |
| `seq.Seq.Head` | `seq/seq.go:332` | Native equivalent | [seq:Head](PARITY.md#seq) |
| `seq.Seq.TryHead` | `seq/seq.go:341` | Native equivalent | [seq:Head](PARITY.md#seq) |
| `seq.Seq.Last` | `seq/seq.go:350` | Implemented | [seq:Last](PARITY.md#seq) |
| `seq.Seq.TryLast` | `seq/seq.go:360` | Implemented | [seq:Last](PARITY.md#seq) |
| `seq.Distinct` | `seq/seq.go:369` | Implemented (pure lazy form) | [seq:Distinct](PARITY.md#seq) |
| `seq.Pair` | `seq/seq.go:385` | Native equivalent | [seq:Pair](PARITY.md#seq) |
| `seq.PairOf` | `seq/seq.go:389` | Native equivalent | [seq:Pair](PARITY.md#seq) |
| `seq.Seq.ZipWith` | `seq/seq.go:393` | Native equivalent | [seq:ZipWith](PARITY.md#seq) |
| `seq.Seq.ZipWith3` | `seq/seq.go:410` | Native equivalent | [seq:ZipWith](PARITY.md#seq) |
| `seq.Zip` | `seq/seq.go:434` | Implemented (pure lazy form) | [seq:Append](PARITY.md#seq) |
| `seq.Numeric` | `seq/seq_extra.go:12` | Blocked | [seq:Numeric](PARITY.md#seq) |
| `seq.Triple` | `seq/seq_extra.go:19` | Native equivalent | [seq:Pair](PARITY.md#seq) |
| `seq.Triple.First` | `seq/seq_extra.go:20` | Native equivalent | [seq:Triple.First](PARITY.md#seq) |
| `seq.Triple.Second` | `seq/seq_extra.go:21` | Native equivalent | [seq:Triple.First](PARITY.md#seq) |
| `seq.Triple.Third` | `seq/seq_extra.go:22` | Native equivalent | [seq:Triple.First](PARITY.md#seq) |
| `seq.Init` | `seq/seq_extra.go:28` | Implemented (pure lazy form) | [seq:Init](PARITY.md#seq) |
| `seq.InitInfinite` | `seq/seq_extra.go:40` | Implemented (pure lazy form) | [seq:Init](PARITY.md#seq) |
| `seq.Singleton` | `seq/seq_extra.go:51` | Native equivalent | [seq:Empty](PARITY.md#seq) |
| `seq.Seq.Tail` | `seq/seq_extra.go:58` | Native equivalent | [seq:Tail](PARITY.md#seq) |
| `seq.Seq.InsertAt` | `seq/seq_extra.go:61` | Implemented (pure lazy form) | [seq:InsertAt](PARITY.md#seq) |
| `seq.Seq.RemoveAt` | `seq/seq_extra.go:82` | Implemented (pure lazy form) | [seq:InsertAt](PARITY.md#seq) |
| `seq.Seq.UpdateAt` | `seq/seq_extra.go:97` | Implemented (pure lazy form) | [seq:InsertAt](PARITY.md#seq) |
| `seq.Seq.Permute` | `seq/seq_extra.go:116` | Implemented (pure lazy form) | [seq:Permute](PARITY.md#seq) |
| `seq.Seq.Iteri` | `seq/seq_extra.go:128` | Implemented | [seq:Length](PARITY.md#seq) |
| `seq.Seq.IsEmpty` | `seq/seq_extra.go:137` | Native equivalent | [seq:IsEmpty](PARITY.md#seq) |
| `seq.Seq.Item` | `seq/seq_extra.go:145` | Native equivalent | [seq:Item](PARITY.md#seq) |
| `seq.Seq.TryFind` | `seq/seq_extra.go:158` | Implemented | [seq:CountBy](PARITY.md#seq) |
| `seq.Seq.TryFindIndex` | `seq/seq_extra.go:168` | Implemented | [seq:Last](PARITY.md#seq) |
| `seq.Seq.TryFindBack` | `seq/seq_extra.go:180` | Implemented | [seq:Last](PARITY.md#seq) |
| `seq.Seq.TryFindIndexBack` | `seq/seq_extra.go:195` | Implemented | [seq:Last](PARITY.md#seq) |
| `seq.Seq.Reduce` | `seq/seq_extra.go:211` | Implemented | [seq:Reduce](PARITY.md#seq) |
| `seq.Seq.ReduceBack` | `seq/seq_extra.go:230` | Implemented | [seq:Reduce](PARITY.md#seq) |
| `seq.Seq.ExactlyOne` | `seq/seq_extra.go:245` | Implemented | [seq:ExactlyOne](PARITY.md#seq) |
| `seq.Seq.TryExactlyOne` | `seq/seq_extra.go:264` | Implemented | [seq:ExactlyOne](PARITY.md#seq) |
| `seq.Seq.Mapi` | `seq/seq_extra.go:275` | Implemented (pure lazy form) | [seq:Mapi](PARITY.md#seq) |
| `seq.Seq.Scan` | `seq/seq_extra.go:288` | Implemented (pure lazy form) | [seq:Pairwise](PARITY.md#seq) |
| `seq.Seq.ScanBack` | `seq/seq_extra.go:304` | Implemented (pure lazy form) | [seq:ScanBack](PARITY.md#seq) |
| `seq.Seq.TryPick` | `seq/seq_extra.go:321` | Implemented | [seq:TryPick](PARITY.md#seq) |
| `seq.Seq.FoldBack` | `seq/seq_extra.go:331` | Implemented | [seq:FoldBack](PARITY.md#seq) |
| `seq.Seq.MapFold` | `seq/seq_extra.go:341` | Implemented | [seq:FoldBack](PARITY.md#seq) |
| `seq.Indexed` | `seq/seq_extra.go:355` | Implemented (pure lazy form) | [seq:Indexed](PARITY.md#seq) |
| `seq.Pairwise` | `seq/seq_extra.go:362` | Implemented (pure lazy form) | [seq:Pairwise](PARITY.md#seq) |
| `seq.Seq.Windowed` | `seq/seq_extra.go:379` | Implemented (pure lazy form) | [seq:Windowed](PARITY.md#seq) |
| `seq.Seq.ChunkBySize` | `seq/seq_extra.go:405` | Implemented (pure lazy form) | [seq:Windowed](PARITY.md#seq) |
| `seq.Seq.SplitInto` | `seq/seq_extra.go:427` | Implemented (pure lazy form) | [seq:SplitInto](PARITY.md#seq) |
| `seq.Contains` | `seq/seq_extra.go:455` | Implemented | [seq:Length](PARITY.md#seq) |
| `seq.Except` | `seq/seq_extra.go:466` | Implemented (pure lazy form) | [seq:Distinct](PARITY.md#seq) |
| `seq.Sum` | `seq/seq_extra.go:483` | Native equivalent | [seq:Sum](PARITY.md#seq) |
| `seq.Seq.SumBy` | `seq/seq_extra.go:492` | Native equivalent | [seq:Sum](PARITY.md#seq) |
| `seq.Min` | `seq/seq_extra.go:501` | Implemented | [seq:Min](PARITY.md#seq) |
| `seq.Max` | `seq/seq_extra.go:513` | Implemented | [seq:Min](PARITY.md#seq) |
| `seq.Seq.MinBy` | `seq/seq_extra.go:525` | Implemented | [seq:MinBy](PARITY.md#seq) |
| `seq.Seq.MaxBy` | `seq/seq_extra.go:539` | Implemented | [seq:MinBy](PARITY.md#seq) |
| `seq.Average` | `seq/seq_extra.go:554` | Native equivalent | [seq:Average](PARITY.md#seq) |
| `seq.Seq.AverageBy` | `seq/seq_extra.go:569` | Native equivalent | [seq:Average](PARITY.md#seq) |
| `seq.Zip3` | `seq/seq_extra.go:583` | Native equivalent | [seq:ZipWith](PARITY.md#seq) |
| `seq.Unzip` | `seq/seq_extra.go:606` | Implemented | [seq:Unzip](PARITY.md#seq) |
| `seq.Concat` | `seq/seq_extra.go:617` | Implemented (pure lazy form) | [seq:Concat](PARITY.md#seq) |
| `seq.AllPairs` | `seq/seq_extra.go:630` | Implemented (pure lazy form) | [seq:AllPairs](PARITY.md#seq) |
| `seq.Map2` | `seq/seq_extra.go:644` | Native equivalent | [seq:ZipWith](PARITY.md#seq) |
| `seq.Iter2` | `seq/seq_extra.go:661` | Native equivalent | [seq:Iter2](PARITY.md#seq) |
| `seq.Exists2` | `seq/seq_extra.go:674` | Native equivalent | [seq:Iter2](PARITY.md#seq) |
| `seq.ForAll2` | `seq/seq_extra.go:690` | Native equivalent | [seq:Iter2](PARITY.md#seq) |
| `seq.CompareWith` | `seq/seq_extra.go:707` | Implemented | [seq:CompareWith](PARITY.md#seq) |
| `seq.Transpose` | `seq/seq_extra.go:726` | Implemented (pure lazy form) | [seq:Transpose](PARITY.md#seq) |
| `seq.Unfold` | `seq/seq_extra.go:768` | Implemented (pure lazy form) | [seq:Unfold](PARITY.md#seq) |
| `seq.RangeStep` | `seq/seq_extra.go:787` | Implemented (pure lazy form) | [seq:Range](PARITY.md#seq) |
| `seq.OfMap` | `seq/seq_extra.go:801` | Implemented (pure lazy form) | [seq:OfMap](PARITY.md#seq) |
| `seq.OfOption` | `seq/seq_extra.go:812` | Native equivalent | [seq:OfOption](PARITY.md#seq) |
| `seq.Interleave` | `seq/seq_extra.go:823` | Implemented (pure lazy form) | [seq:Concat](PARITY.md#seq) |
| `seq.Partition` | `seq/seq_extra.go:846` | Implemented | [seq:GroupBy](PARITY.md#seq) |
| `seq.CountByKey` | `seq/seq_extra.go:859` | Implemented | [seq:GroupBy](PARITY.md#seq) |
| `seq.Seq.Intersperse` | `seq/seq_extra.go:870` | Implemented (pure lazy form) | [seq:Concat](PARITY.md#seq) |
| `seq.Seq.StepBy` | `seq/seq_extra.go:888` | Implemented (pure lazy form) | [seq:StepBy](PARITY.md#seq) |
| `seq.ToMap` | `seq/seq_extra.go:909` | Implemented | [seq:ToMap](PARITY.md#seq) |
| `seq.ToMapBy` | `seq/seq_extra.go:919` | Implemented | [seq:ToMap](PARITY.md#seq) |
| `seq.OfResult` | `seq/seq_result.go:7` | Native equivalent | [seq:OfOption](PARITY.md#seq) |
| `set.Set` | `set/set.go:25` | Implemented | [set:Set](PARITY.md#set) |
| `set.Of` | `set/set.go:32` | Implemented | [set:Set](PARITY.md#set) |
| `set.FromSlice` | `set/set.go:41` | Implemented | [set:Set](PARITY.md#set) |
| `set.Empty` | `set/set.go:44` | Implemented | [set:Set](PARITY.md#set) |
| `set.Set.Add` | `set/set.go:49` | Implemented | [set:Add](PARITY.md#set) |
| `set.Set.Remove` | `set/set.go:61` | Implemented | [set:Add](PARITY.md#set) |
| `set.Set.Union` | `set/set.go:75` | Implemented | [set:Add](PARITY.md#set) |
| `set.Set.Intersect` | `set/set.go:87` | Implemented | [set:Add](PARITY.md#set) |
| `set.Set.Difference` | `set/set.go:98` | Implemented | [set:Add](PARITY.md#set) |
| `set.Set.SymmetricDifference` | `set/set.go:109` | Implemented | [set:Add](PARITY.md#set) |
| `set.Set.Contains` | `set/set.go:116` | Implemented | [set:Contains](PARITY.md#set) |
| `set.Set.Len` | `set/set.go:122` | Implemented | [set:Contains](PARITY.md#set) |
| `set.Set.IsEmpty` | `set/set.go:125` | Implemented | [set:Contains](PARITY.md#set) |
| `set.Set.IsSubset` | `set/set.go:128` | Implemented | [set:Contains](PARITY.md#set) |
| `set.Set.IsSuperset` | `set/set.go:138` | Implemented | [set:Contains](PARITY.md#set) |
| `set.Set.Filter` | `set/set.go:141` | Implemented | [set:Filter](PARITY.md#set) |
| `set.Set.Exclude` | `set/set.go:152` | Implemented | [set:Filter](PARITY.md#set) |
| `set.Set.ForAll` | `set/set.go:157` | Implemented | [set:Filter](PARITY.md#set) |
| `set.Set.Exists` | `set/set.go:167` | Implemented | [set:Filter](PARITY.md#set) |
| `set.Set.CountBy` | `set/set.go:177` | Implemented | [set:Filter](PARITY.md#set) |
| `set.Set.Iter` | `set/set.go:190` | Implemented | [set:Filter](PARITY.md#set) |
| `set.Set.All` | `set/set.go:197` | Native equivalent | [set:All](PARITY.md#set) |
| `set.Set.ToSlice` | `set/set.go:208` | Implemented | [set:Map](PARITY.md#set) |
| `set.Set.Map` | `set/set.go:220` | Implemented | [set:Map](PARITY.md#set) |
| `set.Set.Collect` | `set/set.go:229` | Implemented | [set:Map](PARITY.md#set) |
| `set.Set.Choose` | `set/set.go:240` | Implemented | [set:Map](PARITY.md#set) |
| `set.Set.Fold` | `set/set.go:252` | Implemented | [set:Map](PARITY.md#set) |
| `slice.Slice` | `slice/slice.go:22` | Native equivalent | [slice:Slice](PARITY.md#slice) |
| `slice.Of` | `slice/slice.go:27` | Native equivalent | [slice:Slice](PARITY.md#slice) |
| `slice.FromSlice` | `slice/slice.go:30` | Native equivalent | [slice:Slice](PARITY.md#slice) |
| `slice.Replicate` | `slice/slice.go:34` | Native equivalent | [slice:Replicate](PARITY.md#slice) |
| `slice.Init` | `slice/slice.go:47` | Native equivalent | [slice:Replicate](PARITY.md#slice) |
| `slice.Slice.Filter` | `slice/slice.go:61` | Native equivalent | [slice:Map](PARITY.md#slice) |
| `slice.Slice.Exclude` | `slice/slice.go:72` | Implemented | [slice:Exclude](PARITY.md#slice) |
| `slice.Slice.Append` | `slice/slice.go:77` | Implemented | [slice:Exclude](PARITY.md#slice) |
| `slice.Slice.Truncate` | `slice/slice.go:85` | Implemented | [slice:Exclude](PARITY.md#slice) |
| `slice.Slice.Skip` | `slice/slice.go:97` | Implemented | [slice:Exclude](PARITY.md#slice) |
| `slice.Slice.TakeWhile` | `slice/slice.go:108` | Implemented | [slice:Exclude](PARITY.md#slice) |
| `slice.Slice.SkipWhile` | `slice/slice.go:118` | Implemented | [slice:Exclude](PARITY.md#slice) |
| `slice.Slice.Rev` | `slice/slice.go:128` | Implemented | [slice:Exclude](PARITY.md#slice) |
| `slice.Slice.SortWith` | `slice/slice.go:137` | Implemented | [slice:SortWith](PARITY.md#slice) |
| `slice.Slice.Tail` | `slice/slice.go:144` | Native equivalent | [slice:Tail](PARITY.md#slice) |
| `slice.Slice.InsertAt` | `slice/slice.go:148` | Implemented | [slice:InsertAt](PARITY.md#slice) |
| `slice.Slice.RemoveAt` | `slice/slice.go:161` | Implemented | [slice:InsertAt](PARITY.md#slice) |
| `slice.Slice.UpdateAt` | `slice/slice.go:173` | Implemented | [slice:InsertAt](PARITY.md#slice) |
| `slice.Slice.Iter` | `slice/slice.go:185` | Native equivalent | [slice:Map](PARITY.md#slice) |
| `slice.Slice.Iteri` | `slice/slice.go:192` | Implemented | [slice:Iteri](PARITY.md#slice) |
| `slice.Slice.IsEmpty` | `slice/slice.go:199` | Native equivalent | [slice:IsEmpty](PARITY.md#slice) |
| `slice.Slice.Length` | `slice/slice.go:202` | Native equivalent | [slice:IsEmpty](PARITY.md#slice) |
| `slice.Slice.Head` | `slice/slice.go:205` | Native equivalent | [slice:Head](PARITY.md#slice) |
| `slice.Slice.TryHead` | `slice/slice.go:214` | Native equivalent | [slice:Head](PARITY.md#slice) |
| `slice.Slice.Last` | `slice/slice.go:222` | Implemented | [slice:Last](PARITY.md#slice) |
| `slice.Slice.TryLast` | `slice/slice.go:231` | Implemented | [slice:Last](PARITY.md#slice) |
| `slice.Slice.Item` | `slice/slice.go:239` | Native equivalent | [slice:Head](PARITY.md#slice) |
| `slice.Slice.CountBy` | `slice/slice.go:247` | Implemented | [slice:CountBy](PARITY.md#slice) |
| `slice.Slice.Exists` | `slice/slice.go:258` | Native equivalent | [slice:Exists](PARITY.md#slice) |
| `slice.Slice.ForAll` | `slice/slice.go:268` | Native equivalent | [slice:Exists](PARITY.md#slice) |
| `slice.Slice.TryFind` | `slice/slice.go:278` | Implemented | [slice:CountBy](PARITY.md#slice) |
| `slice.Slice.TryFindBack` | `slice/slice.go:288` | Implemented | [slice:CountBy](PARITY.md#slice) |
| `slice.Slice.Reduce` | `slice/slice.go:298` | Implemented | [slice:CountBy](PARITY.md#slice) |
| `slice.Slice.ToSlice` | `slice/slice.go:311` | Native equivalent | [slice:Slice](PARITY.md#slice) |
| `slice.Slice.Map` | `slice/slice.go:316` | Native equivalent | [slice:Map](PARITY.md#slice) |
| `slice.Slice.Mapi` | `slice/slice.go:325` | Implemented | [slice:Iteri](PARITY.md#slice) |
| `slice.Slice.Collect` | `slice/slice.go:334` | Implemented | [slice:Collect](PARITY.md#slice) |
| `slice.Slice.Choose` | `slice/slice.go:343` | Implemented | [slice:Collect](PARITY.md#slice) |
| `slice.Slice.Fold` | `slice/slice.go:354` | Native equivalent | [slice:Map](PARITY.md#slice) |
| `slice.Slice.FoldBack` | `slice/slice.go:363` | Implemented | [slice:Collect](PARITY.md#slice) |
| `slice.Slice.GroupBy` | `slice/slice.go:372` | Implemented | [slice:Collect](PARITY.md#slice) |
| `slice.Slice.SortBy` | `slice/slice.go:382` | Implemented | [slice:SortWith](PARITY.md#slice) |
| `slice.Slice.SortByDescending` | `slice/slice.go:389` | Implemented | [slice:SortWith](PARITY.md#slice) |
| `slice.Slice.DistinctBy` | `slice/slice.go:396` | Implemented | [slice:Collect](PARITY.md#slice) |
| `slice.Slice.TryPick` | `slice/slice.go:410` | Implemented | [slice:Collect](PARITY.md#slice) |
| `slice.Slice.Scan` | `slice/slice.go:421` | Implemented | [slice:Scan](PARITY.md#slice) |
| `slice.Slice.ScanBack` | `slice/slice.go:432` | Implemented | [slice:Scan](PARITY.md#slice) |
| `slice.Slice.MapFold` | `slice/slice.go:443` | Implemented | [slice:Scan](PARITY.md#slice) |
| `slice.Slice.ZipWith` | `slice/slice.go:455` | Implemented | [slice:ZipWith](PARITY.md#slice) |
| `slice.Slice.ZipWith3` | `slice/slice.go:465` | Implemented | [slice:ZipWith](PARITY.md#slice) |
| `slice.Zip` | `slice/slice.go:478` | Implemented | [slice:ZipWith](PARITY.md#slice) |
| `slice.Distinct` | `slice/slice.go:489` | Implemented | [slice:Distinct](PARITY.md#slice) |
| `slice.Contains` | `slice/slice.go:502` | Native equivalent | [slice:IsEmpty](PARITY.md#slice) |
| `slice.Except` | `slice/slice.go:512` | Implemented | [slice:Distinct](PARITY.md#slice) |
| `taskseq.TaskSeq` | `taskseq/taskseq.go:20` | Blocked | [taskseq:TaskSeq](PARITY.md#taskseq) |
| `taskseq.FromSeq` | `taskseq/taskseq.go:34` | Blocked | [taskseq:FromSeq](PARITY.md#taskseq) |
| `taskseq.TaskSeq.MapAsync` | `taskseq/taskseq.go:56` | Blocked | [taskseq:MapAsync](PARITY.md#taskseq) |
| `taskseq.TaskSeq.FilterAsync` | `taskseq/taskseq.go:90` | Blocked | [taskseq:MapAsync](PARITY.md#taskseq) |
| `taskseq.TaskSeq.Take` | `taskseq/taskseq.go:127` | Blocked | [taskseq:Take](PARITY.md#taskseq) |
| `taskseq.TaskSeq.ForEach` | `taskseq/taskseq.go:160` | Blocked | [taskseq:ForEach](PARITY.md#taskseq) |
| `taskseq.TaskSeq.ToSlice` | `taskseq/taskseq.go:185` | Blocked | [taskseq:ToSlice](PARITY.md#taskseq) |
| `tuple.T2` | `tuple/tuple.go:7` | Native equivalent | [tuple:T2](PARITY.md#tuple) |
| `tuple.T2.First` | `tuple/tuple.go:8` | Native equivalent | [tuple:T2.First](PARITY.md#tuple) |
| `tuple.T2.Second` | `tuple/tuple.go:9` | Native equivalent | [tuple:T2.Second](PARITY.md#tuple) |
| `tuple.T3` | `tuple/tuple.go:13` | Native equivalent | [tuple:T2](PARITY.md#tuple) |
| `tuple.T3.First` | `tuple/tuple.go:14` | Native equivalent | [tuple:T2.First](PARITY.md#tuple) |
| `tuple.T3.Second` | `tuple/tuple.go:15` | Native equivalent | [tuple:T2.Second](PARITY.md#tuple) |
| `tuple.T3.Third` | `tuple/tuple.go:16` | Native equivalent | [tuple:T3.Third](PARITY.md#tuple) |
| `tuple.T4` | `tuple/tuple.go:20` | Native equivalent | [tuple:T2](PARITY.md#tuple) |
| `tuple.T4.First` | `tuple/tuple.go:21` | Native equivalent | [tuple:T2.First](PARITY.md#tuple) |
| `tuple.T4.Second` | `tuple/tuple.go:22` | Native equivalent | [tuple:T2.Second](PARITY.md#tuple) |
| `tuple.T4.Third` | `tuple/tuple.go:23` | Native equivalent | [tuple:T3.Third](PARITY.md#tuple) |
| `tuple.T4.Fourth` | `tuple/tuple.go:24` | Native equivalent | [tuple:T4.Fourth](PARITY.md#tuple) |
| `tuple.Of` | `tuple/tuple.go:28` | Native equivalent | [tuple:Of](PARITY.md#tuple) |
| `tuple.Of3` | `tuple/tuple.go:31` | Native equivalent | [tuple:Of](PARITY.md#tuple) |
| `tuple.Of4` | `tuple/tuple.go:36` | Native equivalent | [tuple:Of](PARITY.md#tuple) |
| `tuple.T2.Unpack` | `tuple/tuple.go:41` | Native equivalent | [tuple:Unpack](PARITY.md#tuple) |
| `tuple.T2.Swap` | `tuple/tuple.go:44` | Native equivalent | [tuple:Swap](PARITY.md#tuple) |
| `tuple.T2.Apply` | `tuple/tuple.go:47` | Native equivalent | [tuple:Apply](PARITY.md#tuple) |
| `tuple.T2.MapFirst` | `tuple/tuple.go:50` | Native equivalent | [tuple:MapFirst](PARITY.md#tuple) |
| `tuple.T2.MapSecond` | `tuple/tuple.go:55` | Native equivalent | [tuple:MapFirst](PARITY.md#tuple) |
| `tuple.T2.Map` | `tuple/tuple.go:60` | Native equivalent | [tuple:MapFirst](PARITY.md#tuple) |
| `tuple.T2.Extend` | `tuple/tuple.go:65` | Native equivalent | [tuple:Extend](PARITY.md#tuple) |
| `tuple.T3.Unpack` | `tuple/tuple.go:70` | Native equivalent | [tuple:Unpack](PARITY.md#tuple) |
| `tuple.T3.Apply` | `tuple/tuple.go:73` | Native equivalent | [tuple:Apply](PARITY.md#tuple) |
| `tuple.T3.MapFirst` | `tuple/tuple.go:78` | Native equivalent | [tuple:MapFirst](PARITY.md#tuple) |
| `tuple.T3.MapSecond` | `tuple/tuple.go:83` | Native equivalent | [tuple:MapFirst](PARITY.md#tuple) |
| `tuple.T3.MapThird` | `tuple/tuple.go:88` | Native equivalent | [tuple:MapFirst](PARITY.md#tuple) |
| `tuple.T3.Map` | `tuple/tuple.go:93` | Native equivalent | [tuple:MapFirst](PARITY.md#tuple) |
| `tuple.T3.DropFirst` | `tuple/tuple.go:98` | Native equivalent | [tuple:Extend](PARITY.md#tuple) |
| `tuple.T3.DropSecond` | `tuple/tuple.go:101` | Native equivalent | [tuple:Extend](PARITY.md#tuple) |
| `tuple.T3.DropThird` | `tuple/tuple.go:104` | Native equivalent | [tuple:Extend](PARITY.md#tuple) |
| `tuple.T3.Extend` | `tuple/tuple.go:107` | Native equivalent | [tuple:Extend](PARITY.md#tuple) |
| `tuple.T4.Unpack` | `tuple/tuple.go:112` | Native equivalent | [tuple:Unpack](PARITY.md#tuple) |
| `tuple.T4.Apply` | `tuple/tuple.go:115` | Native equivalent | [tuple:Apply](PARITY.md#tuple) |
| `tuple.T4.MapFirst` | `tuple/tuple.go:120` | Native equivalent | [tuple:MapFirst](PARITY.md#tuple) |
| `tuple.T4.MapSecond` | `tuple/tuple.go:125` | Native equivalent | [tuple:MapFirst](PARITY.md#tuple) |
| `tuple.T4.MapThird` | `tuple/tuple.go:130` | Native equivalent | [tuple:MapFirst](PARITY.md#tuple) |
| `tuple.T4.MapFourth` | `tuple/tuple.go:135` | Native equivalent | [tuple:MapFirst](PARITY.md#tuple) |
| `tuple.T4.Map` | `tuple/tuple.go:140` | Native equivalent | [tuple:MapFirst](PARITY.md#tuple) |
| `tuple.T4.DropFirst` | `tuple/tuple.go:145` | Native equivalent | [tuple:Extend](PARITY.md#tuple) |
| `tuple.T4.DropSecond` | `tuple/tuple.go:150` | Native equivalent | [tuple:Extend](PARITY.md#tuple) |
| `tuple.T4.DropThird` | `tuple/tuple.go:155` | Native equivalent | [tuple:Extend](PARITY.md#tuple) |
| `tuple.T4.DropFourth` | `tuple/tuple.go:160` | Native equivalent | [tuple:Extend](PARITY.md#tuple) |
| `tuple.Fst` | `tuple/tuple.go:168` | Native equivalent | [tuple:Unpack](PARITY.md#tuple) |
| `tuple.Snd` | `tuple/tuple.go:171` | Native equivalent | [tuple:Unpack](PARITY.md#tuple) |
| `tuple.Thd` | `tuple/tuple.go:174` | Native equivalent | [tuple:Unpack](PARITY.md#tuple) |
| `tuple.Fth` | `tuple/tuple.go:177` | Native equivalent | [tuple:Unpack](PARITY.md#tuple) |
| `tuple.Map2` | `tuple/tuple.go:181` | Native equivalent | [tuple:Map2](PARITY.md#tuple) |
| `tuple.Map3` | `tuple/tuple.go:186` | Native equivalent | [tuple:Map2](PARITY.md#tuple) |
| `tuple.Map4` | `tuple/tuple.go:191` | Native equivalent | [tuple:Map2](PARITY.md#tuple) |
| `tuple.Curry` | `tuple/tuple.go:196` | Blocked | [tuple:Curry](PARITY.md#tuple) |
| `tuple.Uncurry` | `tuple/tuple.go:203` | Blocked | [tuple:Curry](PARITY.md#tuple) |
| `tuple.FromFunc2` | `tuple/tuple.go:208` | Blocked | [tuple:Curry](PARITY.md#tuple) |
| `tuple.ToFunc2` | `tuple/tuple.go:213` | Blocked | [tuple:Curry](PARITY.md#tuple) |
| `tuple.Pair` | `tuple/tuple.go:219` | Native equivalent | [tuple:T2](PARITY.md#tuple) |
| `tuple.PairOf` | `tuple/tuple.go:222` | Native equivalent | [tuple:Of](PARITY.md#tuple) |
| `validation.Validation` | `validation/validation.go:26` | Native equivalent | [validation:Validation](PARITY.md#validation) |
| `validation.Success` | `validation/validation.go:40` | Native equivalent | [validation:Validation](PARITY.md#validation) |
| `validation.Failure` | `validation/validation.go:51` | Implemented | [validation:Failure](PARITY.md#validation) |
| `validation.FromResult` | `validation/validation.go:60` | Implemented | [validation:FromResult](PARITY.md#validation) |
| `validation.FromOption` | `validation/validation.go:69` | Implemented | [validation:FromResult](PARITY.md#validation) |
| `validation.Validation.IsSuccess` | `validation/validation.go:79` | Native equivalent | [validation:IsSuccess](PARITY.md#validation) |
| `validation.Validation.IsFailure` | `validation/validation.go:82` | Native equivalent | [validation:IsSuccess](PARITY.md#validation) |
| `validation.Validation.Unwrap` | `validation/validation.go:85` | Native equivalent | [validation:IsSuccess](PARITY.md#validation) |
| `validation.Validation.UnwrapOr` | `validation/validation.go:93` | Native equivalent | [validation:IsSuccess](PARITY.md#validation) |
| `validation.Validation.UnwrapOrElse` | `validation/validation.go:101` | Native equivalent | [validation:IsSuccess](PARITY.md#validation) |
| `validation.Validation.UnwrapErrors` | `validation/validation.go:109` | Native equivalent | [validation:IsSuccess](PARITY.md#validation) |
| `validation.Validation.ToResult` | `validation/validation.go:117` | Native equivalent | [validation:ToResult](PARITY.md#validation) |
| `validation.Validation.ToOption` | `validation/validation.go:125` | Native equivalent | [validation:ToResult](PARITY.md#validation) |
| `validation.Validation.Map` | `validation/validation.go:135` | Native equivalent | [validation:Map](PARITY.md#validation) |
| `validation.Validation.MapError` | `validation/validation.go:143` | Implemented | [validation:MapError](PARITY.md#validation) |
| `validation.Validation.Bind` | `validation/validation.go:156` | Native equivalent | [validation:Map](PARITY.md#validation) |
| `validation.Apply` | `validation/validation.go:167` | Blocked | [validation:Apply](PARITY.md#validation) |
| `validation.Map2` | `validation/validation.go:181` | Implemented | [validation:Map2](PARITY.md#validation) |
| `validation.Map3` | `validation/validation.go:193` | Implemented | [validation:Map2](PARITY.md#validation) |
| `validation.Map4` | `validation/validation.go:206` | Implemented | [validation:Map2](PARITY.md#validation) |
| `validation.Map5` | `validation/validation.go:220` | Implemented | [validation:Map2](PARITY.md#validation) |
| `validation.Sequence` | `validation/validation.go:239` | Implemented | [validation:Sequence](PARITY.md#validation) |
| `validation.Traverse` | `validation/validation.go:258` | Implemented | [validation:Sequence](PARITY.md#validation) |
